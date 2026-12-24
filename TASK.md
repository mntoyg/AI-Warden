# Active Task: Agent Image and Code Scanning Remediation

## Goal

Triage and remediate fixed HIGH/CRITICAL vulnerabilities in the bundled agent image and the verified CodeQL alert, then make the scan an enforceable CI gate without weakening isolation checks.

## Current Evidence

- Main commit: `47dd737781334e46d164df9486d397b2f12b0152`.
- Main CI run `51499591562`: all six jobs passed.
- Trivy's agent-image informational report: Node packages 38 findings (36 HIGH, 2 CRITICAL); Python packages 108 (97 HIGH, 11 CRITICAL).
- CI blocks on HIGH/CRITICAL OS package findings, but the bundled-agent dependency report ends with `|| true` in `.github/workflows/ci.yml`.
- The scan built npm 10.8.2. Its critical `cross-spawn` 7.0.3 and `tar` 6.2.1 findings are in npm's bundled dependency tree. The scan reports fixed versions 7.1.0 and 7.5.19.
- Aider 0.86.2's package metadata pins `anyio==4.12.1`, `litellm==1.81.10`, and `pillow==12.1.1`. Critical findings report fixes at 4.14.2, 1.83.0, and 13.0.0. GitPython 3.1.46 reports a fix at 3.1.59. Those upstream pins need compatibility review before overriding.
- A read of Aider's current upstream `requirements/common-constraints.txt` still showed `anyio==4.12.1`, `gitpython==3.1.46`, `litellm==1.82.3`, and `pillow==12.1.1`. Its current constraints do not yet meet the scan's fixed versions for those packages.
- The current npm release is 12.2.3 and requires Node `^22.22.2 || ^24.15.0 || >=26.0.0`, while this image intentionally stays on Node 20. npm 11.21.3 supports Node `^20.17.0 || >=22.9.0`. Its upstream lock resolves tar 7.5.22 and cross-spawn 7.0.6. In the PR #17 Trivy output, cross-spawn no longer appears, but `tar` 7.5.22 has 22 HIGH CVE records, with reported fixes split across 7.5.24, 8.0.0, and 8.0.2. This needs package compatibility review before another npm override.
- `core/Dockerfile` pins npm 11.21.3 after Node installation. PR #17 run `51507449866` built and scanned the image. The Node report changed from 36 HIGH/2 CRITICAL to 22 HIGH/0 CRITICAL, and its 22 current records all identify `tar` 7.5.22. The Python report remains 97 HIGH/11 CRITICAL. The Dockerfile still installs the agent CLIs and Aider without a committed lock file.
- GitHub Security settings show Dependency Graph and Dependabot alerts enabled. The latest Dependabot check showed 0 open alerts. CodeQL default setup for GitHub Actions and Python is enabled; its first scan opened one Medium alert for the phase-L fake DNS helper. Secret scanning is enabled.
- CodeQL's first scan later showed one open Medium alert on `main`: `py/bind-socket-all-network-interfaces` at `scripts/drill-fake-dns.py:12`. The helper is copied into a Docker network created with `--internal` by phase L. The planned fix binds only to the DNS container's explicit network IP, with a regression test that rejects unspecified and malformed addresses.
- PR #17 head `5c22de6c000d5481b7e03cdb054e72d5307b0f67` passed static analysis, CVE scan, and ext4/gVisor/Kata in run `51516037085`. The Phase-L IP-ordering fix is included. CodeQL reports no new alert in changed PR code. The default-branch Medium alert remains open until merge and rescan.
- Aider packaging remediation is in progress. Run `51534159407` passed static analysis, image build, `pip check`, Aider version smoke, and the image scan. Trivy reports Node 22 HIGH/0 CRITICAL, all in tar 7.5.22, and Python 7 HIGH/0 CRITICAL. ext4, gVisor, and Kata failed at Phase I. Passing `--no-show-release-notes` removed the prompt and the context-size assertion passed, but LiteLLM still attempted its remote model-cost-map lookup. The package patch skips model-specific remote lookup when local metadata is present. The local follow-up passes the same model as Aider weak/editor and sets LiteLLM's documented `LITELLM_LOCAL_MODEL_COST_MAP=True` to force the bundled map. Local scripts pass 10/10 and `git diff --check` passes. The host denies Bash with `E_ACCESSDENIED`, so validate the no-network fix through CI.

## Baseline

- `python -m unittest discover -s notebook -p "test_*.py" -v`: 17/18 passed; `test_the_cli_reads_what_we_write` failed because the Windows test process could not run `bash`. This matches the existing Windows shell-access limitation and is not caused by a patch.
- `git diff --check`: PASS before edits.
- `docker info --format '{{.ServerVersion}}'`: BLOCKED, permission denied on `dockerDesktopLinuxEngine`.

## Plan

1. Map each CVE finding to its installed package, direct/transitive owner, fixed version, and runtime reachability.
2. Upgrade only compatible fixed dependencies; preserve the public agent CLI contract.
3. Rebuild and scan the image to confirm the npm critical findings are gone, then resolve or assess the remaining HIGH `tar` findings before treating the Node dependency graph as clean.
4. Validate the Aider packaging patch against the installed wheel metadata, `pip check`, CLI smoke test, image CVE scan, and full isolation jobs. Keep the gate unchanged until the image evidence is reviewed.
5. Run the full static and isolation jobs. Promote the scan to blocking only after the agent image is clean in the agreed scope.
6. Update this task and `.ai/HANDOFF.md` with measured results. Keep PR #15 Draft and diagnostic.

## Blast Radius

Bundled agent image dependency graph, image build behavior, CVE scan policy, and the agent CLIs available inside the sandbox.

## Edge Cases

- Agent CLI packages may pin vulnerable transitive versions; installing a newer top-level package may not replace nested copies.
- Fixes can break CLI compatibility or introduce new HIGH/CRITICAL findings.
- CVE counts may include duplicate package/CVE records or findings without an applicable runtime path; triage before changing policy.
- Docker Desktop is currently inaccessible from this environment, so image-level verification cannot run here.
- The CodeQL alert was discovered in a phase-L test helper. The test network is internal-only, which limits reachability, but the helper still binds every interface and should use its assigned network IP.

## Current Blocker / Next

Run `51532264812` passed build, `pip check`, Aider version smoke, and CVE scan with Node 22 HIGH/0 CRITICAL and Python 7 HIGH/0 CRITICAL. Phase I still reported LiteLLM remote model-map access after the package patch. A local follow-up passes the same local model as Aider weak/editor model to avoid remote defaults, while keeping the context-size and no-network assertions. Kata was still running at the last check. Validate this in CI. Remaining scanner records include tar 7.5.22, LiteLLM 1.95.0, setuptools 70.3.0, soupsieve 2.8.4, and Starlette 0.52.1. One soupsieve finding requires Python >=3.11.5, while the current image has Python 3.11.2. Keep PR #17 Draft and do not merge without separate approval.
