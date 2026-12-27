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


## Workflow failure monitoring and cleanup

GitHub Actions status is monitored by `.github/workflows/workflow-monitor.yml`. The `scripts/workflow_monitor.py` script fetches failed job logs, classifies likely causes and writes a sanitized summary into the workflow run. It does not retain complete logs or any user chat text.

The monitor only considers the `vf` branch workflows named `Responsive UI Audit` and `pages build and deployment`. It preserves failed and successful records. A cancellation is removable only when a later successful run of that same workflow supersedes it and both current-HEAD release gates are successful. Any queued, pending or in-progress monitored run blocks cleanup. Each pass deletes at most three eligible cancelled runs.

Test the monitor locally without making API calls:

```bash
cd scripts
python -m unittest -v test_workflow_monitor.py
```

The workflow has the minimum required Actions write and contents read permissions. It runs only for completed runs from this repository's own `vf` branch, on a 15-minute schedule, or by manual dispatch. It does not run pull-request code.

**AI-agent boundary:** The workflow diagnoses and summarizes errors; it does not contain an embedded LLM. The UI orchestrator can wait for an external agent runner and its verified success signal, but no independent coding-agent provider is configured in this repository. Do not report autonomous AI repair unless that runner is explicitly configured and invoked.
