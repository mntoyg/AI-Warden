# Security Policy

> **English summary.** AI Warden is a sandbox for running autonomous AI coding
> agents. If you find a way out of it — a container escape, an egress-filter
> bypass, a way to disarm the canary tripwire, or a way to make it report itself
> armed while enforcing nothing — please open an issue at
> <https://github.com/mntoyg/AI-Warden/issues> with a reproduction. Do not
> include real credentials. The full policy follows.

---

## What Qualifies as a Vulnerability

This project makes four guarantees. Anything that invalidates one of them is a vulnerability:

1. **Host isolation** — the agent can access only the mounted directory. Access to other host files, or a way to make `assert_safe_mount()` accept a path it should reject, is a vulnerability.
2. **Privilege containment** — a way to gain root inside the cage or regain capabilities after `--cap-drop=ALL` and `no-new-privileges` is a vulnerability.
3. **Egress filtering** — a way to send traffic to a destination outside the allowlist, including bypasses through IP literals, DNS tunnels, ports other than 80/443, or relays.
4. **Canary tripwire** — a way to read a canary without detection or disable both monitoring layers is a vulnerability.

### Especially Important Finding Type

**A false claim of protection** — the project's most serious past bugs have shared the same pattern: a control reports itself as "armed" while enforcing nothing
(`inotify_add_watch()` succeeds on 9p but never delivers an event, a sentinel cannot kill, or a breach exits with code 0). Anything that makes AI Warden **appear** to work when it does not is considered more serious than a loud failure.

## What Does **Not** Qualify (see [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md))

- **Kernel-level container escape** — this sandbox relies on Linux namespaces. AI Warden cannot stop a vulnerability that escapes a namespace (use rootless Docker or gVisor for an additional layer).
- **Leaks through channels you explicitly allow** — if the agent can reach `api.anthropic.com`, it can send source code there. The allowlist controls "who it can talk to," not "what it can say" (SSL bumping is intentionally avoided because it would expose every API key to the proxy as cleartext).
- **Code written by the agent and then run on the host** — this is outside the cage's protection.
- **Canaries that cannot be enforced on Docker Desktop bind mounts** — this is a known limitation, measured and reported as `enforced=N/M` at runtime rather than hidden.

## How to Report

Open an issue at <https://github.com/mntoyg/AI-Warden/issues> with:

- Reproducible steps (preferably commands run inside `warden-cli.sh run ... bash`)
- Output from `./scripts/verify-isolation.sh` on your machine
- OS, Docker version, and the result of `awk '$2=="/workspace"{print $3}' /proc/mounts` inside the cage

**Do not include real credentials in an issue** — all canaries in this project are intentionally fake and designed not to trigger secret scanners.

## Dependency CVEs

`trivy` reports around 70 HIGH/CRITICAL findings in the image — almost all are in the agent's own **dependency tree** (`litellm`, `GitPython`, `pillow` from aider, and `tar`/`minimatch` bundled by npm), not in AI Warden code.

**Position:** Those CVEs do not weaken the sandbox because the threat model already assumes the **agent can run arbitrary code as uid 1001**. Containment comes from the capability set, mount boundaries, and egress allowlist, none of which those packages can change. An RCE in litellm gives the agent capabilities it already has.

**What we own and gate in CI:**

| Scope | Policy |
|---|---|
| OS packages in both images | HIGH/CRITICAL = build failure (currently **0**) |
| `/opt/warden/*` (warden code and runtime) | HIGH/CRITICAL = build failure (currently **0**) |
| Bundled agent dependencies | Report findings, but do not gate — we do not control that tree |

The warden venv is created with `--without-pip`, so it contains no package manager
(removing both `pip`/`setuptools` CVEs and the tool that could install arbitrary packages).
The monitor imports only the standard library.

## Latest Review Results

The 2026-09-06 audit findings were fixed and tested with a real exploit for each issue:

- **Symlink redirection** — the monitor writes incident reports to a directory writable by the agent, which could plant a symlink; in sentinel mode, the writer is root. Fixed by using `O_NOFOLLOW` for every write and **preserving evidence** under a name the agent cannot predict, while recording `report_path_tampered` (the redirection attempt is itself evidence).
- **Log / terminal injection** — `/proc/<pid>/cmdline` is attacker-controlled. A process name containing ANSI escapes could erase real lines and forge `[canary] all clear`. Fixed by filtering control characters before including values in reports and logs.
- **Mount guard rails** — added `/home`, `/Users`, `/mnt`, `/media`, `/srv`, `/mnt/<drive>`, and `/cygdrive/<drive>` (previously only `$HOME` and `/mnt/c` were covered).
- **Dangling symlink at a canary path** — `[ -e ]` misses symlinks to nonexistent targets, allowing `cat >` to write through to the destination. Added a `-L` check first.

## Before Using with Real Work

```bash
./scripts/setup-host.sh --check      # Must report no FAIL results
./scripts/verify-isolation.sh        # All four phases must pass
./scripts/warden-cli.sh allowlist list   # Review it as you would a firewall rule
```

See the full checklist in [docs/THREAT_MODEL.md §5](docs/THREAT_MODEL.md).

## If You See Exit Code 99

Canary access means the session should be treated as hostile:

1. Rotate every API key provided to that session.
2. Read `<workspace>/WARDEN_SECURITY_INCIDENT.json`.
3. Review `git diff` / `git log` in the workspace before trusting anything the agent wrote.
4. Check `./scripts/warden-cli.sh logs proxy` to see which destinations it contacted before detection.
