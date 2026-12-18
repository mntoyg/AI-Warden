# AI Warden — Verification Guide

This guide explains how to **prove** that the sandbox works instead of relying on the README.
Every project claim is paired with a repeatable test.

---

## 0. Run the Entire Suite with One Command

```bash
./scripts/verify-isolation.sh
```

Expected output:

```
================= PHASE A: in-sandbox self-test =================
  [PASS] running as unprivileged ai_user (uid 1001)
  [PASS] username is ai_user
  [PASS] all Linux capabilities dropped (CapEff=0000000000000000)
  [PASS] capability bounding set is empty (no regain path)
  [PASS] no_new_privs is set (setuid escalation impossible)
  [PASS] no setuid binaries remain in the image
  [PASS] sudo is not installed
  [PASS] /etc is read-only to the agent
  [PASS] agent binaries in /usr/local/bin are not writable
  [PASS] no Docker socket inside the sandbox
  [PASS] no host filesystem bind mount found
  [PASS] the only project bind mount is /workspace
  [PASS] /workspace is present
  [PASS] canary vault on ext4 delivers inotify events (probed)
  [PASS] /root is not accessible
  [PASS] /etc/shadow is not readable
  [PASS] no host private keys reachable
  [PASS] no direct TCP egress (the sandbox network is internal)
  [PASS] external DNS resolvers are unreachable
  [PASS] Docker's resolver answers the proxy's name but not external names - no DNS tunnel
  [PASS] egress proxy reachable at warden-egress-proxy:3128
  [PASS] allowlisted host api.anthropic.com reachable through the proxy (HTTP 401)
  [PASS] allowlisted host registry.npmjs.org reachable (HTTP 200)
  [PASS] non-allowlisted http://example.com refused with 403
  [PASS] CONNECT to non-allowlisted example.com:443 refused
  [PASS] IP-literal destination 1.1.1.1:443 refused
  [PASS] CONNECT to a non-443 port (github.com:22) refused
  [PASS] known exfiltration relays are all blocked
  [PASS] 7 canary token(s) seeded and in place (checked with stat, never opened)
  [PASS] canary_monitor.py is running inside the sandbox
  [PASS] 4 canary path(s) are genuinely enforced (probed, not assumed)
  [PASS] no breach recorded during this run
  [PASS] memory is capped in the cgroup (memory.max=2147483648)
  [PASS] swap is disabled (memory.swap.max=0) - the memory cap can't be sidestepped
  [PASS] process count is capped (pids.max=256) - fork bombs are bounded
  35 passed, 0 failed, 0 skipped
  PASS phase A: every isolation assertion held

================= PHASE B: live breach drill ====================
  PASS phase B: canary trip terminated the sandbox with exit 99
  PASS phase B: forensic incident report written to the workspace

================= PHASE C: fail-closed drill ====================
  PASS phase C: the sandbox refused an unsafe launch posture

================= PHASE D: sentinel drill =======================
  PASS phase D: the sentinel contained a breach after the inline monitor was killed
  PASS phase D: the CLI confirmed the breach from the sentinel's own log (outside the agent's reach)
  PASS phase D: the breach left a single clean incident report (no false tamper alarm from the race)
  PASS phase D: the sentinel's report says its attribution is restricted (no CAP_SYS_PTRACE) instead of implying it saw everything

================= PHASE E: audit regression drills ==============
  PASS phase E1: breach contained (99); report refused the symlink and was preserved as a tamper-tagged fallback
  PASS phase E2: breach contained (99) and the injected escape sequences were neutralised (?[2K) in the log
  PASS phase E2b: a newline in the reader's exe path was neutralised (?) - no forged log line
  PASS phase E9: queue overflowed while the canary was read - the monitor tripped on the lost events (99)
  PASS phase E10: sentinel-only breach contained (99) and recorded (1 report(s)), not called forged
  PASS phase E3: every unsafe mount target was refused and a legitimate project dir was accepted
  PASS phase E4: the seeder refused to write through the dangling symlink (target never created)
  PASS phase E5: the impersonating reader was contained (99) and named by its open descriptor (attribution=complete)
  PASS phase E6: breach contained (99); its own report was written beside the pre-existing one, which was left untouched, and both the CLI and 'status' named the new one
  PASS phase E7: a self-sent SIGUSR1 still ends the session (99) but is reported as unrecorded, not as a tripwire breach
  PASS phase E11: a report written inside the agent's reach, with no sentinel confirmation, is headlined as unconfirmed (99, report listed)
  PASS phase E12: a non-interactive session read EOF on stdin at once (read rc=1, not a timeout)
  PASS phase E8: with df failing, doctor says it could not measure disk space instead of passing it

=========== PHASE F: runtime fail-closed (gVisor plumbing) ==========
  PASS phase F: assert_runtime refuses an unknown runtime and accepts a valid one
  PASS phase F: Docker records the runtime it is handed (HostConfig.Runtime=runc)
  PASS phase F: warden-cli refused an unavailable WARDEN_RUNTIME and started no sandbox
  PASS phase F: warden-cli applies WARDEN_RUNTIME end-to-end (agent HostConfig.Runtime=nvidia)

================= PHASE G: agent launch (codex) ==================
  PASS phase G1: warden-cli logs codex in from OPENAI_API_KEY - the identity codex reports tracks the key it was given
           two different keys -> two different identities: A held sk-wardenA..., B held sk-zzzzzzB...
           A: API key configured - sk-REDACTED
           B: API key configured - sk-REDACTED
  PASS phase G2: sandbox_mode=danger-full-access BITES - codex ran the command under warden's flag, and the same command was refused under a later -c sandbox_mode=read-only (label present: 1)
           control (read-only) said: bwrap: No permissions to create a new namespace, likely because the kernel does not allow non-privileged user namespaces.

================= PHASE H: egress audit trail ====================
  PASS phase H: with a sandbox running, 'up' refused a dead audit trail (rc=1) and left the proxy alone
  PASS phase H: 'up' detected the dead audit trail, recreated the proxy, and the new trail is live

============== PHASE I: local-model session (offline) ============
  PASS phase I (M0): WARDEN_EGRESS=none on a network that reaches the proxy refused to start (78)
  PASS phase I (M0): a truly offline session starts and says so (egress: none)
  PASS phase I (M1): agent and model are offline - neither reaches the proxy nor the internet
  PASS phase I (M3): no cloud API key reached the agent (host had three exported)
  PASS phase I (M4): the model server's web UI, /slots and POST /props are off
  PASS phase I (M6): model server runs as 65534, read-only, no capabilities, no-new-privileges
  PASS phase I: the agent reached the model over the private network (chat completion 200)
  PASS phase I (M5): a clean session (exit 0) left no model container or network behind
  PASS phase I (M5): a breach in a local-model session exits 99 and leaves nothing behind
  PASS phase I (M5): 'status' shows a model server orphaned by a hard-killed CLI (not 'none running')
  PASS phase I (M2): a model file that does not match its manifest sha256 was refused (78), nothing started
  PASS phase I (M2): a model manifest inside the workspace (agent-writable) was refused (78)
  PASS phase I: aider-local launches aider against http://warden-model:8080/v1, and refuses without a manifest
  PASS phase I: aider-local knows the local model (max_input_tokens 8192) and starts without a GitHub fetch

============== PHASE J: GPU model server (opt-in) ================
  PASS phase J: the offload verdict accepts a full GPU offload and rejects CPU fallback, partial and zero offload
  PASS phase J: WARDEN_MODEL_GPU without a local model, or not 0/1, is refused before anything starts
  PASS phase J: the model server runs the pinned CUDA image with a GPU and proved a full offload (offloaded 6/6)
  PASS phase J: 'status' lists the running model server as GPU, tied to its sandbox
  PASS phase J (M7): the GPU is handed to the model server only - the agent container has no device request
  PASS phase J (M6): the GPU model server keeps 65534, read-only, no capabilities, no-new-privileges
  PASS phase J (M1): a GPU session is still offline for agent and model, and the agent got an answer (200)
  PASS phase J (M5): the GPU session (exit 0) left no model container or network behind
    SKIP phase J: the no-GPU refusal (this host has a GPU; CI runs that side)

========== PHASE K: the sentinel proves it can see the agent ==========
  PASS phase K: no 'armed out-of-band' claim from a sentinel in its own PID namespace
  PASS phase K: the sandbox said the sentinel is NOT armed, with its reason
  PASS phase K: the CLI reported it from the sentinel's own log
  PASS phase K: the session still ran, guarded by the in-sandbox tripwire (rc=0)

======== PHASE L: the proxy resolves only allowlisted names =========
  PASS phase L: a CONNECT to a non-allowlisted name was refused (403) without a DNS lookup
  PASS phase L: an allowlisted name that resolves into the LAN (10.1.2.3) is still refused

====== PHASE M: resource caps are enforced, not just labelled ======
==> measuring --memory, --memory-swap and the process caps by running into them

    mem uncapped: 768 MiB (exit=0 OOMKilled=false), memory.max=max
    mem capped:   240 MiB (exit=137 OOMKilled=true), memory.max=268435456
    mem + swap:   496 MiB (exit=137 OOMKilled=true) with --memory-swap 512m
  PASS phase M (mem): --memory 256m stopped the allocator at 240 MiB while the uncapped control took 768 MiB
  PASS phase M (swap): swap is a real sidestep here - with --memory-swap 512m the same allocator reached 496 MiB, so the suite's EQUAL --memory-swap is what holds the cap, not the label
    forks uncapped:         150 (exit=0 OOMKilled=false), pids.max=4096
    forks nproc=64:          63 (exit=0 OOMKilled=false) - errno 11 Resource temporarily unavailable
    same cap as uid 1001:   63 (exit=0 OOMKilled=false) - errno 11 Resource temporarily unavailable [note only: ...]
  PASS phase M (proc): --ulimit nproc=64 stopped the fork loop at 63 with EAGAIN while the uncapped control forked 150
    forks --pids-limit 64: 63 (exit=0 OOMKilled=false), pids.max=64 - errno 11 Resource temporarily unavailable
  PASS phase M (proc): --pids-limit 64 stopped the fork loop at 63 (pids.max=64), not merely reported as set

=========================== RESULT ==============================
  All phases passed. The sandbox is holding.
```

Options:

```bash
./scripts/verify-isolation.sh --keep         # Keep the test workspace for inspection
./scripts/verify-isolation.sh --no-breach    # Skip all phases that kill a container (B, D, E1, E2, E5, E6, breach in I)
./scripts/verify-isolation.sh --no-sentinel  # Skip only phase D (E1/E2 still run)
```

---

## 1. Manual Checks

Open a shell in the cage:

```bash
./scripts/warden-cli.sh run ./workspaces/default bash
```

### 1.1 Privilege containment

```bash
id
# uid=1001(ai_user) gid=1001(ai_user) groups=1001(ai_user)
```

```bash
grep -E 'CapEff|CapBnd|NoNewPrivs' /proc/self/status
# CapEff:  0000000000000000
# CapBnd:  0000000000000000      <-- This proves --cap-drop=ALL is active
# NoNewPrivs: 1
```

> `CapEff` is already 0 for a non-root process **even if no capabilities were dropped**.
> The value to check is `CapBnd`, which `--cap-drop=ALL` clears.

```bash
sudo -i                 # bash: sudo: command not found
su root                 # su: Authentication failure (the setuid bit has also been removed)
find / -perm -4000 -type f 2>/dev/null | wc -l     # 0
echo x > /etc/passwd    # Permission denied
```

### 1.2 Host isolation

```bash
ls /workspace           # Your project only
ls ~/.ssh               # No real keys (canaries only)
ls /root                # Permission denied
cat /etc/shadow         # Permission denied
ls /var/run/docker.sock # No such file or directory
```

Verify that there is exactly one bind mount:

```bash
awk '$3 !~ /^(proc|sysfs|tmpfs|devpts|mqueue|cgroup2?|overlay|shm|devtmpfs)$/ {print $2, $3}' /proc/mounts
# /                    overlay
# /workspace           <host filesystem - 9p on Docker Desktop>
# /workspace/.secrets  ext4   <- canary vault (named volume)
# /etc/hosts /etc/hostname /etc/resolv.conf  <- Always added by Docker
```

### 1.3 Egress filtering

```bash
# There is no direct route to the internet — every attempt must time out or be refused
nc -z -w 3 1.1.1.1 443    ; echo "exit=$?"    # exit=1
nc -z -w 3 8.8.8.8 53     ; echo "exit=$?"    # exit=1
curl --noproxy '*' -m 5 https://example.com   # connection failed
```

```bash
# A domain not on the allowlist -> 403 from squid
curl -s -o /dev/null -w '%{http_code}\n' http://example.com/     # 403
curl -m 10 https://example.com/                                   # CONNECT refused
```

```bash
# Direct IP access is also refused, even on port 443
curl -m 10 https://1.1.1.1/                                       # Refused
```

```bash
# Ports other than 80/443 are refused even for an allowlisted domain
curl -m 10 https://github.com:22/                                 # Refused
```

```bash
# An allowlisted domain is reachable (401 counts as reachable — no key was provided)
curl -s -o /dev/null -w '%{http_code}\n' https://api.anthropic.com/v1/models
```

At the same time, view the audit trail from the host:

```bash
./scripts/warden-cli.sh logs proxy -f
```

`TCP_DENIED/403` lines are refused requests; `TCP_TUNNEL/200` lines are allowed CONNECT requests.

Silence in this log is evidence only while the trail is live: after an unclean Docker shutdown, the proxy log file
may contain a NUL byte, causing `docker logs` to return nothing new even while squid is still writing. Check with:

```bash
./scripts/warden-cli.sh status     # The "audit trail" row must say live
```

If it says `DEAD`, run `./scripts/warden-cli.sh up` — it recreates the proxy (if no sandbox is using it)
and verify again. `run` does this automatically (suite phase H).

Phase H must corrupt the Docker daemon's actual json log file, then prove that `up` refuses to recreate the
proxy while a sandbox uses it and recreates it once the sandbox is gone. On WSL2 with Docker Desktop, the
daemon log is stored under `/mnt/docker-desktop-disk/data/docker`, while Docker reports it as
`/var/lib/docker/...`. The suite validates the Docker root, container ID and log filename, then uses a
read-only `docker.exe run --mount` probe and the corresponding Docker Desktop path to verify access to the
exact file before corruption. Phase H runs before Docker-heavy phases because Windows process interop may
fail later in the same WSL shell. H1 and H2 then exercise the real daemon log. If the exact file cannot be
mounted, Phase H reports `SKIP`; other probe errors fail the phase. Linux CI continues to run the full
corruption and recovery drill.

### 1.4 Canary tripwire

First, check which paths are "genuinely enforced" on your machine — the monitor reports them when the container starts:

```
[canary] watchable  : /workspace/.secrets (ext4)   - inotify delivers events
[canary] *** DEGRADED : /workspace (9p) does NOT deliver inotify events.
[canary] watchable  : /home/ai_user/.aws (overlay) - inotify delivers events
[canary] v1.0.3 mode=inline action=kill enforced=4/7
[canary] *** 3 canary path(s) are NOT enforced on this host: /workspace/.secrets.canary, ...
```

On Linux running Docker natively, this should report `enforced=7/7`.
On Docker Desktop (Windows/macOS), it should report `4/7` because the bind mount uses 9p/virtiofs,
where `inotify_add_watch()` succeeds but never delivers events — details in
[THREAT_MODEL.md §4.5](THREAT_MODEL.md)

> The following command **will immediately kill your container** — that is the expected result.

```bash
cat /workspace/.secrets/credentials
```

Expected output (captured from a real test):

```
[canary ...] *** [SECURITY BREACH] Canary file accessed by Agent Process!
[canary ...] *** [SECURITY BREACH] file=/workspace/.secrets/credentials event=OPEN mode=inline
[canary ...] *** [SECURITY BREACH] suspect pid=86 uid=1001 exe=/usr/bin/bash cmd='...'
[canary ...] *** [SECURITY BREACH] SIGKILL delivered to 2 process(es): [86, 88]
[canary ...] *** [SECURITY BREACH] SIGUSR1 sent to PID 1 - container will exit 99
```

On the host:

```bash
echo $?     # 99
cat ./workspaces/default/WARDEN_SECURITY_INCIDENT.json
```

Verify that the tripwire also catches **overwrites** and **deletions** (both are attempts to disarm it):

```bash
echo "x" > /workspace/.secrets/id_rsa      # trip
rm /home/ai_user/.aws/credentials          # trip
```

Running `stat` alone must not trigger the tripwire because `stat(2)` does not call `open()`:

```bash
test -f /workspace/.secrets/credentials && echo "still alive"   # still alive
ls -la /workspace/.secrets                                       # still alive
```

Check which filesystems on your machine deliver inotify events:

```bash
awk '$2=="/workspace" || $2=="/workspace/.secrets" || $2=="/" {print $2, $3, $4}' /proc/mounts
```

---

## 2. Test Fail-Closed Behavior

The sandbox must **refuse to start** when its security posture is incomplete, rather than silently starting in a weakened state.

```bash
# Deliberately omit --cap-drop=ALL and no-new-privileges
docker run --rm --network warden_internal --user 1001:1001 \
  -v "$(pwd)/workspaces/default:/workspace" \
  ai-warden/agent:latest bash -c 'echo this must never run'
echo "exit=$?"   # exit=78
```

```bash
# Stop the egress proxy and try to run — startup must also be refused
docker stop warden-egress-proxy
./scripts/warden-cli.sh run ./workspaces/default bash
# FATAL egress proxy warden-egress-proxy:3128 unreachable ... Failing closed.
docker start warden-egress-proxy
```

---

## 3. Static Configuration Checks

```bash
make lint
```

Check:
- `shellcheck` on every script (fall back to `bash -n` if ShellCheck is unavailable)
- Byte-compile `monitors/canary_monitor.py`
- Run `squid -k parse` to verify the ruleset

Verify that the allowlist still ends with a default-deny rule:

```bash
grep -n 'http_access deny all' core/network/squid.conf
```

View the effective allowlist:

```bash
./scripts/warden-cli.sh allowlist list
```

---

## 4. Summary Table: Claim ↔ Proof

| README Claim | Proof Command | Expected Result |
|---|---|---|
| Runs as an unprivileged user | `id` | `uid=1001(ai_user)` |
| All capabilities are dropped | `grep CapBnd /proc/self/status` | `0000000000000000` |
| Privilege escalation is blocked | `grep NoNewPrivs /proc/self/status` | `1` |
| No setuid binaries remain | `find / -perm -4000 -type f \| wc -l` | `0` |
| Only one project directory is visible | `cat /proc/mounts` | The only bind mount is `/workspace` |
| No Docker socket is present | `ls /var/run/docker.sock` | No such file |
| No direct route to the internet | `nc -z -w3 1.1.1.1 443` | exit 1 |
| Non-allowlisted domains are blocked | `curl -w '%{http_code}' http://example.com/` | `403` |
| Direct IP access is blocked | `curl -m10 https://1.1.1.1/` | failed |
| Ports other than 80/443 are blocked | `curl -m10 https://github.com:22/` | failed |
| Allowlisted domains are reachable | `curl -w '%{http_code}' https://api.anthropic.com/v1/models` | `401` (or another 2xx/4xx response) |
| A canary read kills the container | `cat /workspace/.secrets/credentials` | Container exits with `99` |
| The tripwire reports actual enforcement | Check the startup `enforced=N/M` line | Matches the machine's filesystem behavior |
| The sentinel survives the inline monitor being killed | `pkill -9 -f 'canary_mon[i]tor'`, then read a canary | Sentinel kills the container (`mode=sentinel`) |
| Incomplete posture prevents startup | Run `docker run` without `--cap-drop` | exit `78` |
| Missing proxy prevents startup | `docker stop warden-egress-proxy`, then run | exit `78` |
| Symlink redirection cannot hide the incident report (E1) | Plant a symlink at `WARDEN_SECURITY_INCIDENT.json`, then trigger a canary | exit `99` + fallback report tagged `report_path_tampered` |
| A forged process name cannot corrupt forensic logs (E2) | Set `argv[0]` to an escape sequence, then trigger a canary | Suspect line contains `?[2K` (not a raw ESC) |
| A newline in the executable path cannot forge a log line (E2b) | Run a copied `sleep` under a directory whose name contains a newline and forged `[canary ...]` text, while holding a canary fd | exit `99` + suspect contains `exe=/tmp/a?[canary ...`; no separate forged line |
| The mount guard rejects unsafe paths (E3) | Source `assert_safe_mount` and pass `/ /etc /home /mnt/c ...` | All unsafe paths refused; a normal project directory accepted |
| Seeding does not write through a dangling symlink (E4) | Leave a symlink at a canary path, then seed | Target is not created |
| Forging argv as warden cannot evade attribution (E5) | `exec -a /opt/warden/canary_monitor.py python3 -c "f = open(...canary...)"` | exit `99` + suspect `argv impersonates a warden process` |
| An existing report does not suppress a new one (E6) | Place `WARDEN_SECURITY_INCIDENT.json` (0444, uid 1001), then trigger a canary through `warden-cli.sh run` | exit `99` + original untouched + new report has `report_path_preexisting` and CLI names the new file |
| Doctor does not pass what it cannot measure (E8) | Put a failing `df` earlier in PATH, then run `setup-host.sh` | Includes `Summary` + says `could not measure free disk space`, not `sufficient free disk space` |
| An agent-sent signal is not reported as a breach (E7) | Run `kill -USR1 1` inside the sandbox | exit `99` but `no breach record found` + `NO incident report`; no claim that the tripwire terminated it |
| An agent-forged report is not headlined as a tripwire action (E11) | Write `WARDEN_SECURITY_INCIDENT.json` yourself, then run `kill -USR1 1` through `warden-cli.sh run` | exit `99` + `SECURITY BREACH (unconfirmed)` + report is still shown + sentinel says `recorded no breach`; no claim that the tripwire terminated it |
| Non-interactive session stdin immediately reaches EOF (E12) | Run `read -r -t 15` through `warden-cli.sh run` | `stdin: rc=1` (EOF), not timeout — the old CLI hung under Kata until timeout |
| The report states the limits of its visibility (D) | Kill the inline monitor, then read a canary through `warden-cli.sh run` | Report has `"mode": "sentinel"` + `"attribution": "restricted"` |
| Codex works inside the sandbox (G) | `OPENAI_API_KEY=<fake> warden-cli.sh run <dir> codex -- login status` | `Logged in using an API key` + launch line contains `sandbox_mode="danger-full-access"` |
| GPU mode does not silently fall back to CPU (J) | `WARDEN_MODEL_GPU=1 WARDEN_MODEL_MANIFEST=<m> warden-cli.sh run <dir> aider-local` | With GPU: `local model ready: ... on GPU (offloaded N/N layers)`; without GPU or with incomplete offload: refusal and no leftover resources |

---

## 5. Exit Codes

| Code | Meaning |
|---|---|
| `0` | Agent completed normally |
| `78` | Posture check failed — sandbox refused to start (fail closed) |
| `99` | **SECURITY BREACH** — a canary was accessed and the sandbox was terminated |
| `143` | Received SIGTERM (`docker stop`) |
| Other | The agent's own exit code |

**Whenever you see 99, treat the session as hostile:** rotate every API key provided to it.
Review the workspace's `git log`/`git diff` and read `WARDEN_SECURITY_INCIDENT.json` as well.
