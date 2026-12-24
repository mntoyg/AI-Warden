# Active Task: Agent Image CVE Remediation

## Goal

Triage and remediate fixed HIGH/CRITICAL vulnerabilities in the bundled agent image, then make the scan an enforceable CI gate without weakening isolation checks.

## Current Evidence

- Main commit: `47dd737781334e46d164df9486d397b2f12b0152`.
- Main CI run `51499591562`: all six jobs passed.
- Trivy's agent-image informational report: Node packages 38 findings (36 HIGH, 2 CRITICAL); Python packages 108 (97 HIGH, 11 CRITICAL).
- CI blocks on HIGH/CRITICAL OS package findings, but the bundled-agent dependency report ends with `|| true` in `.github/workflows/ci.yml`.
- The scan built npm 10.8.2. Its critical `cross-spawn` 7.0.3 and `tar` 6.2.1 findings are in npm's bundled dependency tree. The scan reports fixed versions 7.1.0 and 7.5.19.
- Aider 0.86.2's package metadata pins `anyio==4.12.1`, `litellm==1.81.10`, and `pillow==12.1.1`. Critical findings report fixes at 4.14.2, 1.83.0, and 13.0.0. GitPython 3.1.46 reports a fix at 3.1.59. Those upstream pins need compatibility review before overriding.
- A read of Aider's current upstream `requirements/common-constraints.txt` still showed `anyio==4.12.1`, `gitpython==3.1.46`, `litellm==1.82.3`, and `pillow==12.1.1`. Its current constraints do not yet meet the scan's fixed versions for those packages.
- The current npm release is 12.2.3 and requires Node `^22.22.2 || ^24.15.0 || >=26.0.0`, while this image intentionally stays on Node 20. npm 11.21.3 supports Node `^20.17.0 || >=22.9.0`. Its upstream lock resolves tar 7.5.22, which exceeds the Trivy fixed version 7.5.19, while cross-spawn remains 7.0.6, below the reported fixed version 7.1.0.
- `core/Dockerfile` now pins npm 11.21.3 after Node installation. This change is not yet built or scanned. The Dockerfile still installs the agent CLIs and Aider without a committed lock file.
- GitHub Security UI confirms Dependabot alerts are disabled and Code Scanning is not enabled. Secret scanning is enabled. There is no Dependabot or Code Scanning alert inventory to triage.

## Baseline

- `python -m unittest discover -s notebook -p "test_*.py" -v`: 17/18 passed; `test_the_cli_reads_what_we_write` failed because the Windows test process could not run `bash`. This matches the existing Windows shell-access limitation and is not caused by a patch.
- `git diff --check`: PASS before edits.
- `docker info --format '{{.ServerVersion}}'`: BLOCKED, permission denied on `dockerDesktopLinuxEngine`.

## Plan

1. Map each CVE finding to its installed package, direct/transitive owner, fixed version, and runtime reachability.
2. Upgrade only compatible fixed dependencies; preserve the public agent CLI contract.
3. Rebuild and scan the image to verify npm's tar finding is gone, and confirm whether the remaining cross-spawn finding still applies to the Linux-only image.
4. Resolve the Aider pinned dependencies with a tested compatible update, then add a regression check for the agent-image gate.
5. Run the full static and isolation jobs. Promote the scan to blocking only after the agent image is clean in the agreed scope.
6. Update this task and `.ai/HANDOFF.md` with measured results. Keep PR #15 Draft and diagnostic.

## Blast Radius

Bundled agent image dependency graph, image build behavior, CVE scan policy, and the agent CLIs available inside the sandbox.

## Edge Cases

- Agent CLI packages may pin vulnerable transitive versions; installing a newer top-level package may not replace nested copies.
- Fixes can break CLI compatibility or introduce new HIGH/CRITICAL findings.
- CVE counts may include duplicate package/CVE records or findings without an applicable runtime path; triage before changing policy.
- Docker Desktop is currently inaccessible from this environment, so image-level verification cannot run here.
- Dependabot and Code Scanning alerting are disabled, so they cannot currently provide a repository-level alert inventory. Enabling either feature changes repository security settings and needs owner authorization.

## Current Blocker / Next

The npm update is applied in this worktree and awaits image/CI validation. Python critical dependency pins remain unresolved. Use the authorized GitHub Actions path to validate this slice, then continue with the Aider pins. Ask the owner separately before enabling Dependabot or Code Scanning settings.
