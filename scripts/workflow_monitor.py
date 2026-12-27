#!/usr/bin/env python3
"""Review trusted GitHub Actions failures and prune only safely superseded cancellations.

The script never reads or writes user chat messages. Failed runs are kept for diagnosis.
Run deletion is disabled by default; trusted CI must opt in with --apply.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

API_ROOT = "https://api.github.com"
UI_AUDIT_NAME = "Responsive UI Audit"
PAGES_NAME = "pages build and deployment"
MONITORED_NAMES = {UI_AUDIT_NAME, PAGES_NAME}
MAX_DELETE_PER_PASS = 3
EXPECTED_REPOSITORY = "toptstudio/Video-Frame-Extractor"
EXPECTED_BRANCH = "vf"
ANSI_ESCAPE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def _headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "toptstudio-workflow-monitor",
    }


def api_request(repo: str, token: str, path: str, method: str = "GET") -> tuple[int, bytes]:
    url = API_ROOT + "/repos/" + quote(repo, safe="/") + path
    request = Request(url, headers=_headers(token), method=method)
    try:
        with urlopen(request, timeout=25) as response:
            return response.status, response.read()
    except HTTPError as exc:
        if method == "DELETE" and exc.code == 204:
            return 204, b""
        detail = exc.read(800).decode("utf-8", errors="replace")
        raise RuntimeError("GitHub API {} {} failed: HTTP {} {}".format(method, path, exc.code, detail)) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("GitHub API request failed: {}".format(type(exc).__name__)) from exc


def api_json(repo: str, token: str, path: str) -> dict[str, Any]:
    _, payload = api_request(repo, token, path)
    return json.loads(payload.decode("utf-8"))


def trusted_run(run: dict[str, Any], repo: str, branch: str) -> bool:
    head_repo = run.get("head_repository") or {}
    base_repo = run.get("repository") or {}
    return (
        run.get("head_branch") == branch
        and head_repo.get("full_name") == repo
        and base_repo.get("full_name", repo) == repo
    )


def safe_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    except ValueError:
        return "[invalid-url]"


def sanitize_log_line(line: str, max_chars: int = 220) -> str:
    """Return a short technical log line without query data or credential values."""
    value = ANSI_ESCAPE.sub("", line).strip()
    value = re.sub(r"https?://[^\s)]+", lambda m: safe_url(m.group(0)), value)
    value = re.sub(
        r"(?i)(authorization|token|password|secret|api[_-]?key)(\s*[:=]\s*)[^\s,;]+",
        r"\1\2[redacted]",
        value,
    )
    value = re.sub(r"[\r\n\t]+", " ", value)
    return value[:max_chars]


def classify_failure(log_text: str) -> str:
    sample = (log_text or "").lower()
    if "syntaxerror" in sample or "indentationerror" in sample or "traceback (most recent call last)" in sample:
        return "python-syntax-or-runtime"
    if "assertionerror" in sample or re.search(r"\b(failed|failure|assertion)\b", sample):
        return "test-or-assertion-failure"
    if "timed out" in sample or "timeout" in sample or "deadline exceeded" in sample:
        return "timeout"
    if "no module named" in sample or "could not find a version" in sample or "pip install" in sample:
        return "dependency-or-installation"
    if "playwright" in sample or "browser has been closed" in sample or "target page" in sample:
        return "browser-runtime"
    if re.search(r"\b(404|403|500|502|503)\b", sample) or "request failed" in sample:
        return "network-or-http"
    return "unclassified-failure"


def error_excerpt(log_text: str, max_lines: int = 4) -> list[str]:
    patterns = re.compile(
        r"syntaxerror|indentationerror|traceback|assertionerror|error:|failed|failure|timed out|exception|no module named",
        re.IGNORECASE,
    )
    lines = [sanitize_log_line(line) for line in (log_text or "").splitlines()]
    candidates = [line for line in lines if line and patterns.search(line)]
    return candidates[-max_lines:]


def is_successful_current_run(run: dict[str, Any] | None, head_sha: str) -> bool:
    return bool(
        run
        and run.get("status") == "completed"
        and run.get("conclusion") == "success"
        and run.get("head_sha") == head_sha
    )


def current_release_gate(runs: list[dict[str, Any]], branch: str, head_sha: str, repo: str = EXPECTED_REPOSITORY) -> tuple[bool, str, dict[str, Any] | None, dict[str, Any] | None]:
    relevant = [r for r in runs if trusted_run(r, repo, branch) and r.get("name") in MONITORED_NAMES]
    current = [r for r in relevant if r.get("head_sha") == head_sha]
    audit_runs = sorted([r for r in current if r.get("name") == UI_AUDIT_NAME], key=lambda x: x.get("created_at", ""), reverse=True)
    pages_runs = sorted([r for r in current if r.get("name") == PAGES_NAME], key=lambda x: x.get("created_at", ""), reverse=True)
    audit = audit_runs[0] if audit_runs else None
    pages = pages_runs[0] if pages_runs else None

    active = [r for r in relevant if r.get("status") in {"queued", "in_progress", "waiting", "pending"}]
    if active:
        return False, "Monitored workflows still have queued, pending or in-progress runs; no cleanup performed.", audit, pages
    if not is_successful_current_run(audit, head_sha):
        return False, "Current HEAD has no completed successful responsive UI audit; no cleanup performed.", audit, pages
    if not is_successful_current_run(pages, head_sha):
        return False, "Current HEAD has no completed successful Pages deployment; no cleanup performed.", audit, pages
    return True, "Current HEAD has successful UI audit and Pages deployment; stale cancellation cleanup is allowed.", audit, pages


def eligible_cancelled_runs(
    runs: list[dict[str, Any]], branch: str, head_sha: str,
    audit_run: dict[str, Any], pages_run: dict[str, Any], limit: int = MAX_DELETE_PER_PASS,
    repo: str = EXPECTED_REPOSITORY,
) -> list[dict[str, Any]]:
    later_success = {UI_AUDIT_NAME: audit_run, PAGES_NAME: pages_run}
    candidates = []
    for run in runs:
        if not trusted_run(run, repo, branch) or run.get("name") not in MONITORED_NAMES:
            continue
        if run.get("status") != "completed" or run.get("conclusion") != "cancelled":
            continue
        if not run.get("head_sha") or run.get("head_sha") == head_sha:
            continue
        success = later_success.get(run.get("name"))
        if not is_successful_current_run(success, head_sha):
            continue
        if run.get("created_at", "") >= success.get("created_at", ""):
            continue
        candidates.append(run)
    candidates.sort(key=lambda item: item.get("created_at", ""))
    return candidates[:max(0, min(int(limit), MAX_DELETE_PER_PASS))]


def collect_runs(repo: str, token: str, branch: str, max_pages: int = 5) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        query = urlencode({"branch": branch, "per_page": 100, "page": page})
        data = api_json(repo, token, "/actions/runs?" + query)
        batch = data.get("workflow_runs", [])
        runs.extend(batch)
        if len(batch) < 100:
            break
    return runs


def collect_failure_summaries(repo: str, token: str, runs: list[dict[str, Any]], branch: str, limit: int = 6) -> list[dict[str, Any]]:
    failed = [r for r in runs if trusted_run(r, repo, branch) and r.get("name") in MONITORED_NAMES and r.get("status") == "completed" and r.get("conclusion") == "failure"]
    failed.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    summaries = []
    for run in failed[:limit]:
        try:
            data = api_json(repo, token, "/actions/runs/{}/jobs?per_page=100".format(run["id"]))
            jobs = [j for j in data.get("jobs", []) if j.get("conclusion") == "failure"]
            for job in jobs[:3]:
                excerpt: list[str] = []
                log_error = None
                try:
                    _, log_bytes = api_request(repo, token, "/actions/jobs/{}/logs".format(job["id"]))
                    log_text = log_bytes.decode("utf-8", errors="replace")
                    excerpt = error_excerpt(log_text)
                    category = classify_failure(log_text)
                except Exception as exc:
                    log_error = type(exc).__name__
                    category = "failed-log-unavailable"
                summaries.append({
                    "run_id": run.get("id"), "workflow": run.get("name"),
                    "head_sha": str(run.get("head_sha", ""))[:12],
                    "job": job.get("name"),
                    "category": category, "excerpt": excerpt,
                    "log_error": log_error, "url": run.get("html_url"),
                })
        except Exception as exc:
            summaries.append({"run_id": run.get("id"), "workflow": run.get("name"), "category": "failed-run-inspection-error", "excerpt": [], "log_error": type(exc).__name__, "url": run.get("html_url")})
    return summaries


def append_step_summary(report: dict[str, Any]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = [
        "# Workflow monitor",
        "",
        "- Branch: `{}`".format(report["branch"]),
        "- Current HEAD: `{}`".format(report.get("head_sha", "unknown")[:12]),
        "- Cleanup gate: {}".format(report["cleanup_gate"]),
        "- Deleted superseded cancellations: {}".format(len(report["deleted_runs"])),
        "- Candidates selected this pass: {}".format(report["candidate_count"]),
        "", "# Failed workflow jobs", "",
    ]
    if not report["failures"]:
        lines.append("No failed runs in the monitored workflow set.")
    for item in report["failures"]:
        lines.append("- Run `{}` / `{}` / job `{}`: **{}**".format(item.get("run_id"), item.get("workflow"), item.get("job"), item.get("category")))
        lines.extend("  - `{}`".format(x) for x in item.get("excerpt", []))
        if item.get("url"):
            lines.append(" - " + item["url"])
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def run_monitor(repo: str, token: str, branch: str, apply: bool, max_delete: int) -> dict[str, Any]:
    branch_data = api_json(repo, token, "/branches/" + quote(branch, safe=""))
    head_sha = branch_data.get("commit", {}).get("sha")
    if not head_sha:
        raise RuntimeError("Could not determine current branch HEAD; cleanup blocked.")
    runs = collect_runs(repo, token, branch)
    failures = collect_failure_summaries(repo, token, runs, branch)
    ready, gate_message, audit_run, pages_run = current_release_gate(runs, branch, head_sha)
    candidates: list[dict[str, Any]] = []
    if ready and audit_run and pages_run:
        candidates = eligible_cancelled_runs(runs, branch, head_sha, audit_run, pages_run, max_delete)

    deleted = []
    if apply and ready:
        for run in candidates:
            status, _ = api_request(repo, token, "/actions/runs/{}".format(run["id"]), method="DELETE")
            if status == 204:
                deleted.append({"run_id": run["id"], "workflow": run.get("name"),
                                "head_sha": str(run.get("head_sha", ""))[:12]})

    report = {
        "branch": branch,
        "head_sha": head_sha,
        "cleanup_gate": gate_message,
        "apply": apply,
        "candidate_count": len(candidates),
        "deleted_runs": deleted,
        "failures": failures,
    }
    append_step_summary(report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", default="vf")
    parser.add_argument("--max-delete", type=int, default=MAX_DELETE_PER_PASS)
    parser.add_argument("--apply", action="store_true", help="Delete only gated superseded cancelled runs; default is dry-run.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token or repo != EXPECTED_REPOSITORY:
        print("ERROR: a GITHUB_TOKEN for {} is required.".format(EXPECTED_REPOSITORY), file=sys.stderr)
        return 2
    if args.branch != EXPECTED_BRANCH:
        print("ERROR: this monitor is restricted to branch {}.".format(EXPECTED_BRANCH), file=sys.stderr)
        return 2
    if args.max_delete < 1 or args.max_delete > MAX_DELETE_PER_PASS:
        print("ERROR: --max-delete must be between 1 and {}.".format(MAX_DELETE_PER_PASS), file=sys.stderr)
        return 2
    try:
        report = run_monitor(repo, token, args.branch, args.apply, args.max_delete)
    except Exception as exc:
        print("WORKFLOW MONITOR FAILED: {}: {}".format(type(exc).__name__, sanitize_log_line(str(exc))), file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
