# Local agent instructions — Video Frame Extractor

Before each task, read this file, AI-CONTEXT.md, relevant source and the central Topt Studio Agent Playbook.

## Central rules
- Central repository: https://github.com/toptstudio/ToptStudio-Agent-Playbook
- Read central AGENTS.md and docs/mandatory-repository-change-gate.md before any cross-repository work.
- For work on any other Topt Studio repository, save and fetch back a central preflight operation record before touching the target; return to update the same record after verification.
- For UI changes, follow docs/automated-ui-audit-and-repair.md and templates/UI-AUDIT-AGENT-SIGNAL.md.

## Preserve the product
- Keep video extraction and downloads in the browser.
- Do not introduce uploads, a framework, an analytics service or a dependency unless clearly required and authorized.
- Preserve language packs, service-worker caching, metadata, navigation, hash behavior and app storage keys.
- Keep index.html and privacy.html on their shared site.css/site.js architecture.
- The guide/privacy pages and the app must each expose working dark and light themes with complete semantic token sets and state parity.
- Do not fix color mismatches through broad search-and-replace; inspect the actual foreground/surface pair and token source.

## UI verification
- Run scripts/test_ui_audit.py and scripts/ui_audit.py against all three routes, both themes and the configured responsive widths.
- Inspect baseline and post-repair screenshots, not only console output. Review position, sizing, overflow, clipping, alignment, spacing, sticky/fixed layers, z-index and colors.
- Treat geometry overlap heuristics as candidate issues until the screenshot confirms them.
- For contrast, use WCAG AA targets and manually inspect gradients, images, overlays, opacity and pseudo-elements.
- Do not report UI or live deployment as verified unless a real browser capture and live response were observed.

## Privacy and agent handshake
- Never copy, store or quote raw user messages in source, notes, context, commit messages, agent task files, audit results or telemetry. Record only a sanitized technical brief and verified technical findings.
- For an orchestrated repair pass, update target context and the central playbook operation record, commit and fetch back the central changes, then emit the exact run/pass success signal. Include playbook_updated=true, playbook_fetched_back=true, target_context_updated=true, target_worktree_ready=true and the full central commit SHA.
- Never write a success signal while editing or before tests/context updates complete. Never accept an old signal.

## Commands
See docs/UI-AUDIT.md. Generated audit artifacts belong under artifacts/ui-audit/ and must not be committed.


## Workflow run monitoring
- Review `.github/workflows/workflow-monitor.yml` and `scripts/workflow_monitor.py` before changing monitor behavior.
- Never delete failed, successful, queued, pending, in-progress or current-HEAD runs. Only superseded cancelled runs are eligible after both current-HEAD UI audit and Pages deployment pass.
- Keep cleanup capped at three per pass and preserve failed logs for diagnosis.
- Do not claim an autonomous model repair ran unless an external coding-agent runner and matching success signal actually ran.
