import unittest
import workflow_monitor as monitor


def run(run_id, name, sha, status, conclusion, created):
    return {
        "id": run_id,
        "name": name,
        "head_sha": sha,
        "head_branch": "vf",
        "head_repository": {"full_name": monitor.EXPECTED_REPOSITORY},
        "repository": {"full_name": monitor.EXPECTED_REPOSITORY},
        "status": status,
        "conclusion": conclusion,
        "created_at": created,
        "html_url": f"https://github.com/toptstudio/Video-Frame-Extractor/actions/runs/{run_id}",
    }


class WorkflowMonitorTests(unittest.TestCase):
    def setUp(self):
        self.head = "a" * 40
        self.audit = run(100, monitor.UI_AUDIT_NAME, self.head, "completed", "success", "2026-12-27T10:02:00Z")
        self.pages = run(101, monitor.PAGES_NAME, self.head, "completed", "success", "2026-12-27T10:01:00Z")

    def test_release_gate_requires_both_successes_on_current_head(self):
        runs = [self.audit, self.pages]
        ready, _, audit, pages = monitor.current_release_gate(runs, "vf", self.head)
        self.assertTrue(ready)
        self.assertEqual(audit["id"], 100)
        self.assertEqual(pages["id"], 101)

    def test_release_gate_stops_when_audit_is_pending(self):
        pending = dict(self.audit, status="in_progress", conclusion=None)
        ready, reason, _, _ = monitor.current_release_gate([pending, self.pages], "vf", self.head)
        self.assertFalse(ready)
        self.assertIn("queued, pending or in-progress", reason)

    def test_release_gate_stops_when_pages_failed(self):
        failed = dict(self.pages, conclusion="failure")
        ready, reason, _, _ = monitor.current_release_gate([self.audit, failed], "vf", self.head)
        self.assertFalse(ready)
        self.assertIn("Pages deployment", reason)

    def test_release_gate_stops_for_any_older_active_deployment(self):
        old_active = run(88, monitor.PAGES_NAME, "b" * 40, "in_progress", None, "2026-12-27T09:55:00Z")
        ready, reason, _, _ = monitor.current_release_gate([self.audit, self.pages, old_active], "vf", self.head)
        self.assertFalse(ready)
        self.assertIn("in-progress", reason)

    def test_only_superseded_cancelled_runs_are_candidates(self):
        cancelled = run(90, monitor.UI_AUDIT_NAME, "b" * 40, "completed", "cancelled", "2026-12-27T09:00:00Z")
        failed = run(91, monitor.PAGES_NAME, "c" * 40, "completed", "failure", "2026-12-27T09:10:00Z")
        current_cancelled = run(92, monitor.UI_AUDIT_NAME, self.head, "completed", "cancelled", "2026-12-27T09:20:00Z")
        candidates = monitor.eligible_cancelled_runs(
            [cancelled, failed, current_cancelled], "vf", self.head, self.audit, self.pages
        )
        self.assertEqual([item["id"] for item in candidates], [90])

    def test_cleanup_candidate_requires_later_success(self):
        recent_cancel = run(93, monitor.UI_AUDIT_NAME, "b" * 40, "completed", "cancelled", "2026-12-27T10:05:00Z")
        candidates = monitor.eligible_cancelled_runs(
            [recent_cancel], "vf", self.head, self.audit, self.pages
        )
        self.assertEqual(candidates, [])

    def test_cleanup_cap_is_three(self):
        cancelled = [
            run(i, monitor.UI_AUDIT_NAME if i % 2 else monitor.PAGES_NAME,
                str(i) * 40, "completed", "cancelled", f"2026-12-27T0{i}:00:00Z")
            for i in range(1, 8)
        ]
        candidates = monitor.eligible_cancelled_runs(cancelled, "vf", self.head,
                                                      self.audit, self.pages, limit=10)
        self.assertEqual(len(candidates), 3)

    def test_failure_classification_finds_python_syntax_error(self):
        self.assertEqual(monitor.classify_failure("Traceback ... SyntaxError: invalid syntax"),
                         "python-syntax-or-runtime")

    def test_failure_classification_finds_dependency_failure(self):
        self.assertEqual(monitor.classify_failure("ModuleNotFoundError: No module named 'playwright'"),
                         "dependency-or-installation")

    def test_failed_runs_are_not_cleanup_candidates(self):
        failed = run(94, monitor.UI_AUDIT_NAME, "d" * 40, "completed", "failure", "2026-12-27T09:10:00Z")
        self.assertEqual(monitor.eligible_cancelled_runs([failed], "vf", self.head, self.audit, self.pages), [])

    def test_forked_head_repository_is_not_trusted(self):
        forked = run(96, monitor.UI_AUDIT_NAME, "e" * 40, "completed", "cancelled",
                     "2026-12-27T08:00:00Z")
        forked["head_repository"] = {"full_name": "forkowner/Video-Frame-Extractor"}
        self.assertEqual(
            monitor.eligible_cancelled_runs([forked], "vf", self.head, self.audit, self.pages), []
        )

    def test_log_sanitization_removes_query_and_secret(self):
        line = monitor.sanitize_log_line(
            "GET https://example.com/error?email=person@example.com TOKEN=abc123"
        )
        self.assertNotIn("person@example.com", line)
        self.assertNotIn("abc123", line)
        self.assertNotIn("?", line)


if __name__ == "__main__":
    unittest.main()
