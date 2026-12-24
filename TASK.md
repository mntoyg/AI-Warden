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
- Run `51546840075` passed static analysis, image CVE scan, ext4, gVisor, and Kata. Phase I verified `aider-local` context 8192 and no GitHub fetch after patching Aider 0.86.2 metadata to FastAPI 0.136.3 and Starlette 1.3.1. Python findings fell from 5 HIGH to 3 HIGH/0 CRITICAL; remaining rows are setuptools 70.3.0 (1) and soupsieve 2.8.4 (2). Node remains 22 HIGH/0 CRITICAL, all in tar 7.5.22. PR #17 remains Draft and still has unresolved findings.
- Latest PR-head CI `51586288785` on `aa970fb33fa91c7242164fe25abfae505a09858b` passed static analysis, CVE scan, ext4, gVisor, and Kata. CodeQL actions and Python jobs also passed. The Trivy diagnostic identifies tar 7.5.22 at `usr/lib/node_modules/npm/node_modules/tar/package.json` and soupsieve 2.8.4 at `opt/agents/venv/lib/python3.11/site-packages/soupsieve-2.8.4.dist-info/METADATA`. The setuptools 70.3.0 finding has no `PkgPath`; Trivy inventory reports target `Python`, `FilePath=unknown`, and no installed files, while setuptools 84.2.1 is present at the venv METADATA path. Do not upgrade blindly; exact filesystem ownership remains unknown. The diagnostic reporter and unit tests are on PR #17, with no change to the CVE gate.

## Baseline

- `python -m unittest discover -s notebook -p "test_*.py" -v`: 17/18 passed; `test_the_cli_reads_what_we_write` failed because the Windows test process could not run `bash`. This matches the existing Windows shell-access limitation and is not caused by a patch.
- `git diff --check`: PASS before edits.
- `docker info --format '{{.ServerVersion}}'`: BLOCKED, permission denied on `dockerDesktopLinuxEngine`.

## Plan

1. Keep the setuptools 70.3.0 finding visible and investigate only if Trivy supplies a package file or another filesystem owner. Current package inventory has no `PkgPath` or installed-file list for that record.
2. Evaluate a Python 3.11.5+ runtime source for SoupSieve fixes. Do not force 3.0+/4.x into Python 3.11.2; keep the current 2.8.4 version until a runtime change passes CLI and isolation tests.
3. Track npm's tar 8 migration. Do not use a tar override: tar 8 has a changed API and requires Node >=22, while npm 11 supports Node 20 and published npm 12.2.3 still bundles tar 7.5.22.
4. Keep the bundled-agent CVE report informational and leave the Warden-owned blocking gate unchanged until owner policy and runtime scope are agreed.
5. Keep PR #17 Draft; no merge is authorized. PR #15 remains Draft and diagnostic.

## Blast Radius

Bundled agent image dependency graph, image build behavior, CVE scan policy, and the agent CLIs available inside the sandbox.

## Edge Cases

- Agent CLI packages may pin vulnerable transitive versions; installing a newer top-level package may not replace nested copies.
- Fixes can break CLI compatibility or introduce new HIGH/CRITICAL findings.
- CVE counts may include duplicate package/CVE records or findings without an applicable runtime path; triage before changing policy.
- Docker Desktop is currently inaccessible from this environment, so image-level verification cannot run here.
- The CodeQL alert was discovered in a phase-L test helper. The test network is internal-only, which limits reachability, but the helper still binds every interface and should use its assigned network IP.

## Current Blocker / Next

Run `51586288785` on head `aa970fb33fa91c7242164fe25abfae505a09858b` passed static, image scan, ext4, gVisor, and Kata; CodeQL actions/Python passed. Remaining findings are Node tar 7.5.22 (22 HIGH), Python setuptools 70.3.0 (1 HIGH, no path or installed files in Trivy inventory), and soupsieve 2.8.4 (2 HIGH at a known venv path). The isolated worktree now has an uncommitted candidate switching to `python:3.11-slim-bookworm` with a >=3.11.5 guard; this keeps the Python 3.11 line while CI must verify image build, Aider CLI behavior, scan, and all isolation suites. SoupSieve stays at 2.8.4 until that candidate passes. npm tar 8 is not a safe override because of its API migration and Node >=22 requirement; published npm 11/12 still carry tar 7. Keep PR #17 Draft and do not merge without separate approval.
