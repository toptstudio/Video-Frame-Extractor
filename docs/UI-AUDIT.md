# VF UI audit commands

Install the browser-audit dependencies:

```bash
python -m pip install -r requirements-ui-audit.txt
python -m playwright install chromium
```

Run a responsive dual-theme audit:

```bash
python -m http.server 8765
python scripts/ui_audit.py --base-url http://127.0.0.1:8765 --stage after
```

Run the bounded AI-agent repair loop:

```bash
python scripts/ui_audit.py --base-url http://127.0.0.1:8765 --repair --agent-command "YOUR_AGENT_RUNNER"
```

The configured agent receives run metadata through these environment variables: UI_AUDIT_RUN_ID, UI_AUDIT_PASS, UI_AUDIT_RUN_DIR, UI_AUDIT_AGENT_TASK, UI_AUDIT_AGENT_SIGNAL and UI_AUDIT_REPO_ROOT. Its task file contains only sanitized technical findings; it never contains a raw incoming message. Consult the central playbook's automated UI audit guide and agent signal template for the mandatory handshake.

Screenshots and reports are written to artifacts/ui-audit/ and ignored by Git. The CI workflow uploads the artifacts for 14 days.
