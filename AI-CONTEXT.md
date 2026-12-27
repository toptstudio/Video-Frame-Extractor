# Video Frame Extractor — AI Context

> Maintained from repository source on 2026-12-27. Re-fetch the current branch before relying on this summary.

## Repository
- Repository: toptstudio/Video-Frame-Extractor
- Active branch: vf
- Public site: https://vf.toptstudio.xyz/
- Primary output: extract and download still frames from a video in the browser.
- The project is a static HTML/CSS/JavaScript site; do not assume a bundler or frontend framework.

## Source map
- index.html — tool guide and homepage.
- privacy.html — privacy/storage/third-party disclosure.
- app.html — browser video/frame extraction application.
- site.css — shared visual design system for index.html and privacy.html.
- site.js — shared guide/privacy theme control and table-of-contents navigation.
- sw.js — service worker and Cache Storage/offline shell.
- lang/ — translation resources consumed by the application.
- manifest.json — install metadata.
- scripts/ui_audit.py — Playwright responsive/theme audit and optional signal-gated AI repair orchestrator.
- scripts/test_ui_audit.py — dependency-free helper and signal validation tests.
- docs/UI-AUDIT.md — local audit commands and workflow.
- .github/workflows/ui-audit.yml — browser audit CI for branch vf.

## Theme and state contracts
- At least two complete modes are required: light and dark.
- index.html and privacy.html use root data-theme plus shared semantic tokens in site.css.
- app.html retains its existing body.dark/body.light theme behavior.
- All three pages share localStorage preference key vtf-theme. Explicit user choice wins; guide/privacy pages fall back to system preference when no stored choice exists.
- Language preference remains vtf-locale.
- Theme switching must not reset page navigation, extraction state, selected input, progress or form values.
- Dark and light tokens must be checked separately; gradients, imagery, transparency and layered UI require screenshot review.

## Browser processing and privacy invariants
- Video processing stays in browser code. Do not add a video-upload endpoint or change extraction/download behavior without explicit scope.
- Do not claim that local video processing means the entire website is offline or makes no network requests.
- Keep the privacy page aligned with app.html, site.js, sw.js, localStorage, advertising code and hosting behavior.
- Never save raw user messages/prompts in source, context, commits, reports, telemetry or screenshots. Store only sanitized technical scope and evidence.

## Commands
Install and prepare Chromium:
```bash
python -m pip install -r requirements-ui-audit.txt
python -m playwright install chromium
```

Run the default 3-route × 6-viewport × 2-theme audit:
```bash
python -m http.server 8765
python scripts/ui_audit.py --base-url http://127.0.0.1:8765 --stage after
```

Run focused helper tests:
```bash
cd scripts && python -m unittest -v test_ui_audit.py
```

Run the bounded AI repair handshake with a configured coding-agent launcher:
```bash
python scripts/ui_audit.py --base-url http://127.0.0.1:8765 --repair --agent-command "YOUR_AGENT_RUNNER"
```

Agent environment variables include UI_AUDIT_RUN_ID, UI_AUDIT_PASS, UI_AUDIT_AGENT_TASK, UI_AUDIT_AGENT_SIGNAL, UI_AUDIT_RUN_DIR and UI_AUDIT_REPO_ROOT. A matching success signal is accepted only after validating that the central playbook commit is reachable from main. See central docs/automated-ui-audit-and-repair.md and templates/UI-AUDIT-AGENT-SIGNAL.md.

## Verification and release
- UI audit workflow: .github/workflows/ui-audit.yml
- Screenshots and JSON/Markdown reports are local CI artifacts under artifacts/ui-audit/ (ignored by Git; CI retention 14 days).
- The audit includes layout-region sizing/position/gap/grid metrics, horizontal overflow, interactive overlap/clipping candidates, sticky/fixed z-index layers, contrast samples, token completeness, anchors, names, theme persistence, browser errors and HTTP/request failures.
- A successful source workflow is not proof of deployed CDN freshness. Wait for the matching Pages workflow, then fetch live URLs with cache-busting and verify the public site separately.
- Use the central playbook mandatory repository-change gate before changes outside the central playbook; return there to record verified outcomes.


## Workflow monitoring
- Review failed run summaries from the workflow monitor GitHub Step Summary; inspect linked failed job logs for root cause.
- The monitor never deletes failed, successful, current-HEAD or active runs. It removes at most three older cancelled runs per pass, only after current vf HEAD has a successful UI audit and Pages deployment and no tracked run remains active.
- Run helper tests using `cd scripts && python -m unittest -v test_workflow_monitor.py`.
- The monitor classifies failures and safely cleans run history; no independent external AI coding-agent executable is configured. Use the signal-gated UI runner only when an authorized agent provider is configured.
