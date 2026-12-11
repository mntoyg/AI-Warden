# Changelog

Follows [Keep a Changelog](https://keepachangelog.com/) and [SemVer](https://semver.org/).

---

## [Unreleased]

**CI failures must be loud — not a security fix; sandbox behavior is unchanged** (no tag required)

### Added

- **`alarm` job in `.github/workflows/ci.yml`:** A red CI run opens/comments on a single `ci-red` issue; the next fully green run
  closes it (does not run on `pull_request`; skipped/cancelled jobs do nothing; every write is read back with retries). The weekly
  schedule had been red for three weeks (2026-10-26, 11-02, 11-09) without anyone noticing because the cron had no owner for GitHub to email.
- **`scripts/ci-status.sh`:** covers what the alarm cannot — C1 latest run is green, C2 a schedule run occurred within 8 days
  (catches a cron that never fired), C3 weekly gate is green or a newer run is green, C4 red CI requires an open `ci-red` issue
  (the alarm's witness), C5 no stale issue remains after green CI; exit 2 means nothing was measured (not green). Its 10-fixture
  `--self-test` runs in CI's static job, and each assertion has been tested to ensure it can fail.
- Rehearsed on a real runner with `workflow_dispatch` (red → open issue, red again → comment, green → close).
  **Not yet rehearsed:** skipped/cancelled paths and an actual `schedule` event.

---

## [1.2.12] — 2026-11-11

**Verification: phase G *measures* login and `sandbox_mode` behavior instead of matching one codex phrase**

Not a security fix — **no sandbox behavior changed at all**, so v1.2.11 is not superseded.
What changed is what the test suite can prove, and it no longer breaks when upstream changes its wording.
(Rebuild the agent image to update the version banner: `./scripts/warden-cli.sh build`.)

### Fixed

- **CI had been red for three weeks because phase G read *wording* instead of *state*:** schedules on 2026-10-26
  (run 40323195599), 11-02 (41468736318), and 11-09 (42646837760) failed on the exact same line across all three runtimes —
  `FAIL phase G: codex launch is not usable (rc=0, logged_in=0, sandbox_off=1)` — while Static analysis and Image CVE scan
  passed every time. No commit occurred between the last green run (10-19, 39253372657) and the first red run. **The cage never
  broke.** `rc=0` showed login succeeded and `sandbox_off=1` showed `sandbox_mode="danger-full-access"` was still sent.
  The only missing signal was that `codex login status` had changed its wording.

| codex-cli | Output from `codex login status` |
  |---|---|
  | 0.161.0 (last green run) | `Logged in using an API key - sk-...` |
  | 0.167.1 (current) | `API key configured - sk-warde***00000` + `Authentication is checked when you send a request.` |

  Phase G grepped directly for `Logged in using an API key`, so it became a false negative as soon as the image was rebuilt
  (CI rebuilds on every run). Proved this by manually running the same wrapper line on both image versions before changing any code.

- **`monitors/canary_monitor.py` still reported `1.2.11`:** the project version string lives in **three files across two languages** —
  `core/entrypoint.sh`, `scripts/warden-cli.sh`, and `monitors/canary_monitor.py:58`. This version bump missed the third because
  the search used `grep --include="*.sh"`. Result: `warden-cli.sh status` said `v1.2.12`, but the suite's canary banner still said
  `v1.2.11`, and the **incident report JSON** (`warden_version`) would also have cited the wrong version after a breach.
  Found by reading real run output, not trusting `status`.

### Changed

- **Phase G is split into two measurements, each made to FAIL against a sabotaged wrapper first:**

  - **G1 — the key codex holds must *follow* the key warden sent:** send two fake keys with different prefixes
    and suffixes, then require codex's identity line to differ and each line to include its own key prefix
    (`sk-wardenA***` vs `sk-zzzzzzB***`). Reworded fixed text cannot satisfy this; neither can a stale
    `~/.codex/auth.json` or a key sourced from `.env` instead of the environment.
  - **G2 — `sandbox_mode=danger-full-access` must *bite*, not just be sent:** our own log line
    `launching agent ... sandbox_mode="danger-full-access"` is a **label**. It only proves that *we sent* the flag.
    The new 0.167.1 subcommand `codex sandbox -- <cmd>` makes codex **act**: under the warden flag, the command can run
    and write outside the workspace. When overridden with `-c sandbox_mode="read-only"` (the later `-c` wins), codex falls
    back to its own bubblewrap, which **cannot create a user namespace under `cap-drop=ALL`**; the same command is denied.
    The label is printed *alongside* the measurement, not in place of it.

  Table proving both checks have teeth (phase-G-only scratch harness, sabotaged warden-cli):

  | wrapper | G1 | G2 |
  |---|---|---|
| Original | PASS | PASS |
| Login removed | **FAIL** — `codex never reported holding a key - nothing was measured` | PASS |
| `sandbox_mode` removed | PASS | **FAIL** — `dfa_wrote=0, label=0` |

  Each check fails only when its own guard is broken; neither masks the other.

- **Assert on output, not rc** (`codex exec` once exited 0 even though every inner command failed). Phase G no longer checks `g_rc`.
- G2's marker is assembled at runtime (`printf "%s-%s" WARDEN DFAWROTE`) so `grep -qx` can be satisfied only by output
  from a command inside the cage — warden logs echo the entire command line (v22).
- Phase G failure notes strip CLI chrome (banner, `[ ok ]`, `[warden]`) before printing so the output shows **what codex said**,
  not the surrounding frame — the same lesson as E3 in v1.2.11.
- Suite `--help` printed a fixed line range (`sed -n '2,57p'`) that dropped the Usage line after three phase G explanation
  lines were added — changed it to `2,60p`.

### Measured

Image rebuilt with `build --pull` in this session (previously in session 14):

| CLI in image | Before (v1.2.8–v1.2.11) | After |
|---|---|---|
| codex-cli | 0.161.0 | **0.167.1** |
| claude | 2.1.197 | 2.1.197 |
| aider | 0.86.2 | 0.86.2 |

- `codex login --with-api-key` **still does not call the API** on 0.167.1 (`API key saved. Authentication is checked when you send a request.`),
  so phase G can still use fake keys without spending money or adding secrets to CI.
- `~/.codex/auth.json` is still written as `{"auth_mode": "apikey", "OPENAI_API_KEY": "..."}`.
- `codex login status` returns rc 1 when not logged in and rc 0 when a key is present — a real signal, but not used as the sole
  evidence under the rule "assert on output, never rc".
- **The real codex path with the user's key remains untested** — `Quota exceeded` (credits exhausted, not a cage bug).
  v1.2.12 therefore verifies the login path with fake keys only, as phase G was designed to do.

## [1.2.11] — 2026-10-10

**Security: mount guard rejects entire removable-media volumes (udisks and macOS layouts)**

Rebuild the agent image to update the version banner (`./scripts/warden-cli.sh build`). The fix is in
`scripts/warden-cli.sh`, which runs on the host, so it takes effect as soon as it is pulled.

### Security

- **`assert_safe_mount()` allowed an entire USB/external disk to be mounted when auto-mounted by udisks:** The old rule checked
  only the *names* of parent directories (`/media`, `/run/media`, `/cygdrive`), which caught `/media/<label>` but not the deeper
  udisks layout `/media/<user>/<label>`. Its parent `/media/alice` matched no rule, so **the whole USB stick passed silently**.
  macOS `/Volumes` was also completely uncovered, both `/Volumes` and `/Volumes/<label>`.
- **Fix — ask the kernel instead of guessing from names:** added `is_mount_point()` (uses `mountpoint -q` when available;
  otherwise compares device numbers with the parent using `stat -c %d` / BSD `stat -f %d`). If a path is under `/media`,
  `/run/media`, `/cygdrive`, or `/Volumes` **and is itself a filesystem mount point**, reject it and suggest mounting a project
  directory inside it instead. Added `/Volumes` to both the shared-parent list and the drive-parent rule.
- **No blanket rejection:** project folders *inside* a volume (`/media/alice/USB-STICK/project`) and ordinary directories
  that are not mount points (`/media/alice/notes`) remain mountable — both are drill acceptance tests. Mount points elsewhere
  (for example `/data` with its own disk) are valid layouts and are unaffected.
- **Expanded drill E3:** mounted three real tmpfs volumes (`/media/alice/USB-STICK`, `/run/media/bob/DATA`, `/Volumes/BACKUP`)
  and **verified each was a mount point before testing** (a rejection is meaningless if mounting failed). The drill container
  gets `--cap-add SYS_ADMIN` to mount — unrelated to sandbox posture, which remains `--cap-drop=ALL`. Reproduced against old code:
  the drill reported four leaks (`LEAK:/Volumes`, `LEAK:/media/alice/USB-STICK`, `LEAK:/run/media/bob/DATA`,
  `LEAK:/Volumes/BACKUP`) with no `SETUP:` line and no `REGRESSION:`.
- **`--cap-add SYS_ADMIN` is insufficient on an AppArmor host:** the `docker-default` profile directly denies `mount`, so the
  drill could not mount on GitHub runners (it works on Docker Desktop, WSL2 without AppArmor). PR #10's first run caught this
  because the **positive control** counted three issues instead of allowing an unproven rejection to pass. Added
  `--security-opt apparmor=unconfined` to the drill container (not the sandbox), made the drill print mount failure reasons,
  and updated phase E3's report to show `SETUP:` instead of hiding it.

## [1.2.10] — 2026-10-08

**Verification: phase M measures the remaining limits — swap and process count, not just `--memory`**

Not a security fix — sandbox behavior is unchanged (rebuild the agent image to update its banner:
`./scripts/warden-cli.sh build`).

### Added

- **Phase M expands from `--memory` to the entire phase A resource section**, which previously only *read* four cgroup values:
  - **Swap** — reading `memory.swap.max=0` used to report "swap is disabled; the RAM cap cannot be bypassed." Now it measures
    the bypass case: run again with `--memory 256m --memory-swap 512m`; **496 MiB** was measured (versus 240 MiB when swap equals
    memory) on Docker Desktop. Swap is a real bypass; setting `--memory-swap` **equal to** `--memory` is what blocks it,
    not the label. If a machine has no usable swap, the phase prints SKIP with both values rather than a blind pass.
  - **Process count** — `scripts/drill-fork-count.py` forks until the kernel rejects it and prints the count (the probe must
    survive its own death: a shell loop fails silently, so it uses `os.fork()` in try/except + `flush=True`). Measured
    `--ulimit nproc=64` → **stops at 63 with EAGAIN** (enforced on every runtime); `--pids-limit 64` → stops at 63,
    `pids.max=64` (runc only — under gVisor it counts **host tasks**; under Kata it is not enforced in the guest, so the phase
    prints SKIP with the reason instead of claiming an unmeasured result).
  - Both checks were tested in reverse: remove the guard → all 150 forks succeed with no rejection → **both FAIL, exit 1**.
  - **`RLIMIT_NPROC` is a per-uid budget and counting scope depends on the host** — the first PR #9 run made ext4 red:
    GitHub's runner itself uses uid 1001, so a container configured with `nproc=64` and uid 1001 could not start (`exit=255`,
    fork 0). After the fix, the same limit allowed uid 4242 to fork 63 times but uid 1001 only **4** (run 37764437022).
    On Docker Desktop, 100 uid 1001 processes in another container were not counted (manual measurement: fork 63 then EAGAIN).
    The phase therefore measures the mechanism with unused uid 4242 and tests uid 1001 as note-only; it also guards that a probe
    that never ran is reported as **not measured**, not as a working limit (see `docs/THREAT_MODEL.md` §4.4).
- `scripts/drill-fork-count.py` — phase M helper (not included in any image).

## [1.2.9] — 2026-10-08

**Verification: memory limits are *measured*, not read from labels (phase M) + actual Kata/gVisor figures**

Not a security fix — sandbox behavior is unchanged, but what the test suite can prove has changed.
(Rebuild the agent image to update the banner to the verified version: `./scripts/warden-cli.sh build`.)

### Added

- **Phase M — directly measured memory limit:** phase A only *read* `/sys/fs/cgroup/memory.max` and reported
  `memory is capped`, a label rather than proof of enforcement — the project's recurring pattern of a control reporting itself
  armed when it enforces nothing. The new phase allocates beyond `--memory` with `scripts/drill-alloc-memory.py`
  (16 MiB at a time and **touches every page** because `bytearray(n)` may not actually touch memory). The final `alloc N MiB`
  line is the measurement because cgroup kills with SIGKILL — the process cannot report its own death. Run once **without a cap**
  first as a positive control (otherwise an allocator failure for another reason could look like enforcement).
- `scripts/drill-alloc-memory.py` — phase M helper (not included in any image).

### Measured

Measured on 3 runtimes (local Docker Desktop + temporary branch `kata-memcap-probe`, CI runs 37749560187 / 37751167935)
with the same allocator, allocating 16 MiB at a time and touching every page:

| runtime | effective cap `256m` | effective cap `1024m` | overhead | `.State.OOMKilled` | `memory.max` inside cage |
|---|---|---|---|---|---|
| runc (Docker Desktop) | 240 MiB | 1008 MiB | ~16 MiB | `true` | Matches cap |
| runsc (gVisor, CI) | 208–224 MiB | 976 MiB | ~48 MiB | `true` | **No file to read** |
| kata (CI) | 144 MiB | 896 MiB | ~112–128 MiB | **`false`** | Matches cap |

- **`--memory` is enforced on all three runtimes** (no case where a label claims a cap that is not enforced) — answers the open
  question from session 13: "`--memory` under Kata has not been measured."
- Kata sets VM size = cap + 32 MiB (`-m 288M` / `-m 1056M`; without a cap, `-m 2G`, Kata's default). Overhead is **fixed,
  not proportional**, so the CLI's default `4g` still leaves ~3.9 GiB for the agent.
- Under Kata `exit=137` but `OOMKilled=false` — the guest kernel killed the process, which the host cannot see.
  **Do not infer OOM from this flag.**
- Under gVisor, `/sys/fs/cgroup/memory.max` is absent inside the cage, so phase A can only `skip` — external measurement
  (phase M) is the only proof that the cap works.

### Fixed (docs)

- README used to say "11 phases" and its table stopped at **K** — phase L (v1.2.6) had never been added.
  It now lists 13 phases, including L and M.

## [1.2.8] — 2026-10-08

### Security

- **Entrypoint (PID 1) no longer claims the tripwire sent SIGUSR1:** when a breach record existed, the entrypoint used to log
  `SIGUSR1 received from the canary tripwire`, but both `breach.flag` and the workspace are under the agent's control, and the
  agent can send the signal itself. It now logs `SIGUSR1 received with a breach record present (written inside the agent's reach)`
  — following E11, which corrected the CLI headline. Drill **E11** also checks this line (the user chose this fix on 2026-10-08).
  Rebuild the agent image.

## [1.2.7] — 2026-10-08

**Security/fix: breach headline follows evidence (E11) · non-interactive sessions no longer hang under Kata (E12)**

Rebuild the agent image (`./scripts/warden-cli.sh build --pull`): the stdin fix is in the entrypoint.

### Security

- **CLI headline attributed a report forged by the agent to the tripwire:** the agent could write `WARDEN_SECURITY_INCIDENT.json`
  into the workspace and run `kill -USR1 1`; the CLI then displayed `SECURITY BREACH: the canary tripwire terminated this sandbox`
  even though the sentinel (outside the agent's control) saw nothing. This only enabled a false positive, but the headline claimed
  an author the CLI could not verify. The headline now appears only when the sentinel confirms the event. Otherwise the CLI says
  `SECURITY BREACH (unconfirmed)` (still exits 99, shows the report, and advises key rotation). Trade-off: real breaches involving
  home-directory canaries (`~/.aws`, `~/.ssh`) seen only by the inline monitor, and all breaches under gVisor/Kata (sentinel not
  armed), are also marked unconfirmed. New drill **E11** (the user selected this fix on 2026-10-08).

### Fixed

- **Under Kata, non-interactive sessions hung forever whenever the agent asked a question:** without `-i`, runc gives `/dev/null`
  as stdin (EOF), but Kata provides a pipe that never closes. Aider hung on its first-run prompt (`anon_pipe_read`, measured on a
  runner), so the Kata suite hung in phase I every time. When not on a TTY, the CLI now sets `WARDEN_STDIN=closed` and the
  entrypoint runs the agent with `</dev/null` inside the cage: every runtime now gives the agent immediate EOF as runc always did
  (interactive `-it` sessions are unchanged). First tried `docker run -i ... </dev/null`, but **it did not work** — Kata still
  did not forward EOF (E12 still timed out). New drill **E12**. Rebuild the agent image.

### Docs

- THREAT_MODEL §4.1: Kata measurement table (PID namespace, inotify, `--pids-limit` not enforced in guest, stdin).

### Added

- **Limited Kata Containers support:** new CI job `Kata Containers drills` (full suite, real session through the proxy, breach → 99,
  fork bomb stopped by nproc). Like gVisor, the sentinel is unavailable and reports `NOT armed` explicitly (user decision, 2026-10-08).

## [1.2.6] — 2026-10-07

**Security: block DNS exfiltration through the egress proxy · inotify queue overflow no longer hides canary reads · sentinel-only breaches get a record**

Rebuild both images (`./scripts/warden-cli.sh build --pull`): the fixes are in the proxy image (`squid.conf`) and agent image (monitor).
Verified on real images in CI (ext4 + gVisor) — **the suite has not yet run on Docker Desktop** (released from a cloud session
because v1.2.5 had a real leak and the repo is public).

### Security

- The monitor used to ignore `IN_Q_OVERFLOW` (wd -1): when the inotify queue filled (16384), the kernel dropped later events,
  including canary opens, while the monitor still reported itself armed (measured by stopping the monitor and generating 24,000
  events in the vault → no breach). Queue overflow is now a breach (exit 99), with `events lost: inotify queue overflowed`
  and a record that does not claim a read occurred, but says it cannot rule one out. The CLI also reports it from sentinel logs.
  New drill **E9** (fails against old code in the harness: `E9 NOT KILLED`, rc 0). See THREAT_MODEL §4.6.
  We have not reproduced an agent overflowing a monitor queue that is still running (2–8 C flooders at `--cpus 2` did not overflow it).
- **DNS exfiltration through the egress proxy:** Squid resolved every domain the agent sent in CONNECT (because the `private_dst`
  `dst` ACL came before the allowlist), then returned 403 — domain-label data reached an attacker's name server. Non-allowlisted
  names are now rejected by name before resolution; DNS rebinding protection remains. New phase **L** (real proxy image + fake DNS
  that records queries; fails on the old config). See THREAT_MODEL §4.2.
- **A sentinel-only breach had no report and was called "possibly forged":** on a Linux workspace with mode 0755, the sentinel
  (root without DAC override) could not write a report in 6/6 attempts. If it killed the inline monitor first, no report existed,
  and the CLI headline said "possibly forged termination" despite `Confirmed by the sentinel` in its output (found while rehearsing
  a demo on a runner). The host-side CLI now writes `WARDEN_SECURITY_INCIDENT.sentinel-log.<ts>.json` from the sentinel log
  (schema `ai-warden/breach-witness/1`, noclobber prevents following symlinks) and does not call it forged when the sentinel
  confirms it. New drill **E10**.
- A monitor that could not probe a directory (`unknown`) used to count the path in `enforced=N/M`. It now shows `UNVERIFIED`
  and does not count it (on a 0755 workspace, the sentinel reports `enforced=0/1` instead of `1/1`; the path is still watched).
- Self-test **3b2**: Docker's resolver (127.0.0.11) inside the cage must not resolve external names (3b previously checked only
  direct access to 1.1.1.1 and skipped if `dig` was unavailable), with a positive control proving the resolver still resolves the proxy name.

## [1.2.5] — 2026-09-27

**Fix: under gVisor, high process counts no longer silently kill the sandbox**

### Fixed

- Under gVisor (`WARDEN_RUNTIME=runsc`), `--pids-limit` counts gVisor tasks on the host (Sentry + one stub per address space),
  not processes in the cage. The CLI's limit of 512 therefore **killed the entire sandbox** with exit 2 and no message when the
  cage had ~150–300 processes (v1.2.4 CI only showed "limited by killing"). Under runsc, the CLI now sets the host cap to 8x
  (default 4096), letting `RLIMIT_NPROC` (512, actually enforced by gVisor) stop processes inside the cage: the fork bomb stops
  at 508 with EAGAIN and the session survives (measured through the CLI on a runner). CLI reports
  `processes : bounded by nproc 512 inside; host task cap 4096`.
  The fork-bomb step in the gVisor CI job now enforces EAGAIN while the session survives (under v1.2.4 the sandbox died without errno 11).

## [1.2.4] — 2026-09-27

**Security: sentinel must prove it can see the agent before arming · first real gVisor run (CI)**

### Security

- **Under gVisor (`WARDEN_RUNTIME=runsc`), the sandbox claimed the sentinel was `armed out-of-band` even though it could not see
  or stop the agent** — runsc silently ignored `--pid container:<agent>` (rc 0), giving the sentinel its own PID namespace. It saw
  only itself, `kill -USR1 1` signalled itself, and it could not hear inotify events from another sandbox (measured on a GitHub
  runner with runsc installed). Reproduced on Docker Desktop with a docker shim that removed `--pid` from the sentinel command:
  an agent that killed the inline monitor and read a canary **survived and exited 0** while the log claimed the sentinel was armed.
  The sentinel now checks **before the agent starts** whether PID 1 in its namespace is the agent's `warden-entrypoint`.
  If not, it does not arm: its own log says `[NOT ARMED] mode=sentinel: <reason>`, the sandbox says
  `canary sentinel : NOT armed - ...`, and the CLI repeats the status from the sentinel log (which the agent cannot write).
  The session continues with the inline tripwire watching — under gVisor, an agent that kills the inline tripwire is not contained,
  which is now **stated plainly** instead of claiming two layers (drill K — 3 of 4 checks FAILED on v1.2.3).

### Fixed

- **gVisor: every session launched through the CLI failed with exit 78** — Docker's built-in DNS (127.0.0.11) did not answer
  in gVisor's netstack, so the sandbox could not resolve `warden-egress-proxy` and failed closed (the proxy IP remained reachable).
  On non-runc runtimes, the CLI now adds `warden-egress-proxy` (and `warden-model` for local-model sessions) to `/etc/hosts` with `--add-host`.
- The in-cage self-test used the **filesystem name** to judge canary-vault support (`9p` = unsupported). Under gVisor, the vault
  appeared as `9p` but delivered events inside the cage. It now **measures** with the monitor's own probe (volume → PASS,
  9p bind mount → FAIL — both paths tested).
- Self-test: under gVisor `pids.max` inside the cage is `max` (a simulated gVisor cgroup), but RLIMIT_NPROC is enforced
  (`--ulimit nproc=40` → fork 39 then EAGAIN), and the CLI already sets it to 512. If no pids cap is visible, self-test accepts
  a bounded `ulimit -u` instead; phase A uses the same rlimit as the CLI.
  **Measured limitation:** under gVisor `--pids-limit` (512) counts host gVisor tasks, not cage processes. Above ~150–300
  processes the entire sandbox exits 2 without a message (not OOM; without `--pids-limit`, 400 forks succeed) — the fork bomb
  remains limited, but by killing the session rather than returning EAGAIN (THREAT_MODEL §4.1).
- Test suite: phases A and B now use `WARDEN_RUNTIME` too (previously they always ran on runc, even in the "gVisor" pass);
  phases D and E7 accept "sentinel NOT armed" **only outside runc**. CLI wording changed from `sentinel attached` to
  `sentinel started ... it arms only if it can see the agent`.

### Added

- CI job **`gVisor (runsc) drills`**: installs runsc on the runner and runs the full suite with `WARDEN_RUNTIME=runsc`;
  a real session must connect through the proxy and report the sentinel NOT armed, a real breach must exit 99, and a fork bomb
  must stay below 2000 processes.

## [1.2.3] — 2026-09-26

### Fixed

- Since v1.2.1, `warden-cli.sh status` displayed only the file named `WARDEN_SECURITY_INCIDENT.json`. A breach in a workspace
  that already had a report wrote a new file named `WARDEN_SECURITY_INCIDENT.<mode>....json`, so status showed only the old report
  and missed the new one (a regression I introduced in v1.2.1). It now displays every report file (drill E6 adds an assertion —
  FAILS with v1.2.2).

## [1.2.2] — 2026-09-26

**Hardening: monitor logs can no longer be forged with injected lines**

### Security

- The monitor's `sanitize()` allowed newlines and tabs. A process whose executable path contained a newline (from a directory
  with a newline in its name) could make the monitor print an entire forged line such as
  `[canary ...] *** [SECURITY BREACH] file=... mode=sentinel` into the log — the format parsed by v1.2.1's sentinel witness.
  This could not yet attack the witness (the sentinel cannot read uid 1001's exe), but such log forgery must not be possible.
  Every control character, including newline and tab, now becomes `?` (drill E2b — FAILS with v1.2.1: the forged line appeared).

### Fixed

- `status`: the sentinel row had no indentation (`docker --format` strips leading spaces).
- `doctor` (`setup-host.sh`): if `df` returned no number, the script (`set -euo pipefail`) **silently died there** — it did not
  check host posture or repository integrity and printed no summary, only rc=1. If it survived, it passed the disk check without
  measuring it. It now passes only when a value is measured (reports GB); otherwise it warns that the value could not be measured
  and continues through all checks (drill E8 — FAILS on the old code).

## [1.2.1] — 2026-09-26

**Security: trustworthy incident records — upgrade from v1.2.0 and earlier**

### Security

- **A new breach report could be swallowed by an existing file** — the monitor used `O_TRUNC` to write
  `WARDEN_SECURITY_INCIDENT.json`; if an existing 0444 file (from an earlier breach or planted by the agent) blocked the write,
  the monitor assumed "peer monitor already wrote it." A second breach in the same workspace then had **no record**, and the CLI
  pointed to the old report (reproduced: after two consecutive breaches, the report still described the first). It now uses
  `O_EXCL`; when the path already exists, the monitor writes its own separate record (`report_path_preexisting`). The CLI displays
  only reports created during the current session (drill E6 — FAILS with v1.2.0).
- **The agent could forge a tripwire signal** — PID 1 runs under the same uid as the agent, so `kill -USR1 1` produced a log
  claiming "from the canary tripwire" and the CLI pointed to a report that did not exist. It still exited 99 (fail closed), but
  the entrypoint said `no breach record found` and the CLI said `NO incident report ... possibly forged` (drill E7 — FAILS with
  v1.2.0). The `SIGUSR1` handler now runs once per session.
- **A witness the agent cannot forge** — the sentinel container's log is the only record the agent cannot write, but the sentinel
  previously ran with `--rm`, so its log disappeared with it. The CLI now reads the log before removing the container and prints
  `Confirmed by the sentinel (outside the agent's reach): <canary> was opened.` or `recorded no breach` (including what it watched).
  It accepts only exact lines printed by the sentinel and paths it actually watched (drill D must see confirmation; E7 must not —
  FAILS with v1.2.0).

### Fixed

- `warden-cli.sh status` never showed model servers. If the CLI was forcibly killed (no trap), it left the model server consuming
  2.2 GB RAM (and GPU resources in GPU mode) while status said `none running`. It now has a "Local model servers" section showing
  CPU/GPU and `ORPHANED`, with a cleanup command (tested with a real `kill -9`).
- `aider-local` no longer prints ProxyError at startup: the CLI sends aider metadata for `openai/warden-local`
  (context = `WARDEN_MODEL_CTX`, cost 0), so it no longer fetches the model list from GitHub and sees the real context size
  (aider previously saw metadata as `{}`).

### Tests

- Phase I: an orphaned model server must appear as `ORPHANED` in `status` (and must be proven to exist); aider-local must see
  the session's `max_input_tokens` without fetching from GitHub. Phase J: status for an active GPU session must show the GPU and
  tie it to the sandbox — all three checks FAIL on v1.2.0 before the fix.
- `--no-breach` now skips the breach check in phase I too (previously it still ran and exited 99).

## [1.2.0] — 2026-09-26

**Feature: run a local model on GPU with proof — full offload or reject**

### Added

- `WARDEN_MODEL_GPU=1` (per-invocation only; not read from `.env`) — the `aider-local` session model server uses the same
  `llama.cpp:server-cuda` build as CPU (b10991, digest-pinned) and receives `--gpus all` **only on the model container**;
  the agent gets no device.
- After the health check, the CLI reads the server's own load log and requires `offloaded N/N layers to GPU`; otherwise it stops
  the model and rejects the run. A CUDA image without a visible GPU prints `no usable GPU found, --gpu-layers option will be ignored`,
  reports healthy, and quietly runs on CPU (reproduced) — a "GPU mode" that is not actually using a GPU, the exact behavior this
  project is designed to catch.
- If Docker cannot pass `--gpus`, reject **before** pulling the multi-GB CUDA image. Reject `WARDEN_MODEL_GPU` values other than
  0/1, and reject use without `WARDEN_MODEL_MANIFEST`.

### Tests

- New phase **J**: evaluator for b10991's real log lines (full offload / CPU fallback / partial / zero), config guard, and
  machine-specific behavior — with GPU: real session through CLI (digest-pinned CUDA image, full offload, no device request for
  agent, offline, existing hardening, nothing left behind); without GPU (CI): must reject without creating anything, while the
  other side reports SKIP, not PASS. **Three checks FAIL on v1.1.0** (old CLI ignored `WARDEN_MODEL_GPU`, ran on CPU, and said
  `local model ready`).
- Ran the no-GPU path on the development machine with a docker shim that makes `--gpus` fail; a shim that silently strips `--gpus`
  also proved the real CLI guard: it rejected with rc=1 and left nothing behind.
- Measured with Qwen2.5-Coder-1.5B-Instruct `q8_0` at ctx 8192 (table in README): CPU generation 11–14 tok/s, peak RAM 2.29 GB
  (within the `4g` cap); GPU (RTX 3050 4 GB) generation 54–71 tok/s, prompt 3060 tok/s, VRAM 1.95 GB; aider fixed bugs in both modes.

## [1.1.0] — 2026-09-26

**Feature: use your own local model, fully offline**

### Added

- `WARDEN_MODEL_MANIFEST=<manifest.json> warden-cli.sh run <folder> aider-local` — aider connects to a llama.cpp server
  (`ghcr.io/ggml-org/llama.cpp:server`, digest-pinned) on a session-private `internal` network containing only the agent and
  model: no proxy, no egress route, no cloud key, and no `.env`. The GGUF file must match the manifest's sha256, and the manifest
  must be outside the workspace; otherwise exit 78 before creating anything. The model server runs as 65534, read-only, with no
  capabilities, with the web UI and `/slots` disabled, and is removed with the network and all egress paths
  (THREAT_MODEL §3.7, `.ai/design-local-model.md`).
- Entrypoint posture `WARDEN_EGRESS=none` — a session claiming to be offline must prove that neither the proxy nor direct routes
  are reachable; otherwise exit 78 (independent of `WARDEN_STRICT`).
- `warden-cli.sh stop` also cleans up model servers and networks left behind by a killed session.

### Tests

- New phase **I**, 12 checks using the public `stories260K.gguf` model (1.2 MB, sha256-pinned) so CI can run it:
  M0 (offline posture in both directions), M1, M2 (file modified + manifest in workspace), M3, M4, M5
  (exit 0 and 99 — must prove the model actually started, or it would be a vacuous pass), M6, and the agent can call the model.
  **Five checks FAIL on v1.0.6**, then all pass.
- Real path: `aider-local` answered with a notebook-trained GGUF (SmolLM2-135M smoke), `egress: none`, and no leftovers;
  codex on the new image still answered and was killed with exit 99 when it read the honeypot.

---

## [1.0.6] — 2026-09-26

**Integrity fix for the egress audit trail — upgrade recommended for everyone**

All changes are in `scripts/warden-cli.sh` (the entrypoint and monitor only changed their version strings).

### Fixed

- **The egress audit trail could silently die** — `docker logs warden-egress-proxy` is the record of every outbound request
  (README). If Docker shut down uncleanly, a NUL byte could remain in the proxy's JSON log file; after that, `docker logs`
  returned **nothing new** even though Squid continued writing and the proxy stayed `healthy`. The test machine had been in this
  state for **10 days** (519 NUL bytes after 2026-09-16 16:01 UTC). It was found because a control CONNECT to `api.openai.com`
  did not appear in the log. `docker restart` did not help because the same file was reused.
  `warden-cli.sh up` (and `run`, which calls `up`) now **proves** the trail is live: it writes a nonce to the proxy's stderr and
  must read it back from `docker logs`. If this fails and no sandbox is using the proxy, it creates a new proxy container (with a
  fresh log file) and repeats the proof. If a sandbox is using it, the CLI **refuses** (it does not cut egress for a running
  session or run without an audit trail). `status` shows `audit trail live/DEAD`; `logs proxy` warns when output was truncated.

### Tests

- New phase **H**: corrupt the proxy log file with the same NUL bytes as the real incident (first verify that this actually
  kills the trail). H1 with a sandbox running → `up` must exit nonzero and leave the proxy untouched; H2 without a sandbox →
  `up` must create a new proxy and restore a live trail. **Both checks FAIL on v1.0.5** (`up` returned rc=0, "already running").

---

## [1.0.5] — 2026-09-24

**Launcher usability/trust fix — users running `codex` with an API key should upgrade**

All changes are in host-side scripts (no entrypoint or monitor changes). The tag was delayed until today because tagging requires
rebuilding the image, which pulls a newer agent CLI; the demo recording was near at the time (the 2026-09-21 demo was postponed,
so rebuilding and releasing is now clear).

### Fixed

- **`warden-cli.sh run <folder> codex` did not actually work with an API key** — codex-cli 0.154.0 did not read
  `OPENAI_API_KEY` from the environment ("Not logged in" followed by repeated 401s), and codex's own sandbox (requires
  bubblewrap + user namespace) could not run under `--cap-drop=ALL`: every shell command failed "due to sandbox permissions",
  but `codex exec` still exited 0. The launcher now pipes the key from the environment into `codex login --with-api-key`
  (not through argv) and explicitly launches codex with `-c sandbox_mode="danger-full-access"` — AI Warden is the sandbox
  (THREAT_MODEL §3.6).
- **`demo.sh` act 4 skipped agent handoff despite a key** — it checked only exported keys, while `.env` is the recommended key
  store; it also had no codex check. It now checks both sources (without reading the value), and the requested agent must prove it
  can log in and return `READY` through the sandbox or act 4 FAILS.

### Tests

- New phase **G**: with a fake key, the launcher must log in to codex (`Logged in using an API key`) and launch it with
  `sandbox_mode="danger-full-access"` — FAILS on the pre-fix code (`Not logged in`).
- Rebuilding for this release pulled **codex-cli 0.156.1** (up from 0.154.0), so the real path was repeated with a real key:
  login succeeded, `sandbox: danger-full-access`, shell commands worked, and codex was killed with **exit 99** after reading the
  honeypot, with a sentinel report (`attribution: restricted`, `warden_version: 1.0.5`).

### Docs

- Demo runbook now uses codex + `OPENAI_API_KEY` in `.env`, **do not rebuild on recording day**, and must run from Git Bash
  (`bash` in PowerShell on the test machine is WSL, not Git Bash).
- `docs/THREAT_MODEL.md` §3.6 explains why codex's own sandbox is disabled in AI Warden.

---

## [1.0.4] — 2026-09-16

**Forensic honesty fix — upgrade recommended, especially before demos or recording**

The on-disk incident report is often written by the out-of-band sentinel (which wins the write race). It has only `CAP_KILL`,
so it cannot read the agent's `/proc/<pid>/fd` or `/proc/<pid>/exe`, but the report did not disclose that. A process holding a
canary fd could appear as `"canary named in argv"` with an empty `exe`, or as `"suspects": []` if argv did not name the canary —
which reads like "nobody did it," even though the inline monitor saw full evidence for the same breach. This is the project's
recurring forensic bug pattern: a control reports that it works but tells people nothing useful.

### Fixed

- **Reports state how reliable attribution is** — every incident report has new `attribution`
  (`complete` / `restricted` / `unavailable`) and `attribution_note` fields with a sentence explaining the result. The monitor
  counts `EACCES`/`EPERM` while reading each process's fd table and exe link (`ENOENT` for a process that exited during scanning
  is not counted). The sentinel therefore honestly reports `restricted`, and a short-lived reader such as `cat` gets `unavailable`
  instead of an unexplained empty list. `[SECURITY BREACH]` log lines report the same state. Schema remains `ai-warden/breach/1`
  (fields only added).
- **Forging warden argv can no longer hide a process from attribution** — the monitor skipped processes whose argv contained
  warden markers (`canary_monitor.py`, `/opt/warden/`, `warden-entrypoint`) so it would not identify itself. But a process can
  choose its own argv: a canary reader running as `exec -a /opt/warden/canary_monitor.py sleep 25` disappeared from both monitors'
  attribution, and the log falsely said "no process still holds the file open" (found while testing the new verdict through
  `warden-cli.sh run`; containment still worked, exit 99). Markers now suppress only *argv clues*; fd evidence checks every
  process and identifies the process using the forged argv as
  `"open file descriptor (argv impersonates a warden process)"`.
- **Unchanged:** kill and SIGUSR1 order/timing, and **no additional capability** was given to the sentinel — see
  `docs/THREAT_MODEL.md` §3.3.

### Tests

- Phase D (sentinel drill through `warden-cli.sh run`) **fails if** the sentinel report lacks
  `"attribution": "restricted"` — verified that this assertion fails on the v1.0.3 image.
- New phase **E5**: a canary reader forging warden argv must be contained (99), identified via fd, and the report must not say
  it could not identify the process.
- `scripts/demo.sh` act 3 checks for a valid attribution verdict in the report.

---

## [1.0.3] — 2026-09-15

**Correctness/trust fix — upgrade recommended, especially before demos or recording**

Rehearsing a real demo (`warden-cli run`, sentinel enabled) on Docker Desktop revealed that a legitimate breach printed a false
alarm claiming the incident report had been redirected by a symlink, even though there was no tampering — a false alarm, the
project's recurring pattern of a control reporting incorrectly.

### Fixed

- **False "report redirected by a symlink" alarm during a normal race** — the inline monitor and out-of-band sentinel watched
  the same canary vault. When a breach occurred, both fired and **raced to write** `WARDEN_SECURITY_INCIDENT.json`. The winner
  wrote mode 0444; the loser got EACCES from the same `O_TRUNC` call. v1.0.1 interpreted every error as "redirected by symlink"
  and left an empty fallback file. Now **only errno ELOOP** (O_NOFOLLOW hit an actual symlink) counts as tampering; other errors
  with a normal report already present mean the peer wrote it → quiet log, no false alarm or empty file. Real symlink-redirection
  detection is unchanged (phase E1 remains green).
- Removed the obsolete `dns_v4_first` directive from Squid 5, which printed `ERROR: ... is obsolete` on every proxy build.

### Tests

- Phase D checks the incident report after a breach: **fails if** a benign breach produces `report_path_tampered` or an empty
  fallback file (the check that would catch this bug).
- Phases A–F all green (local exit 0); a dry-run breach left one clean report.

---

## [1.0.2] — 2026-09-15

**Security release — users of v1.0.1 should upgrade**

While turning an audit exploit into a permanent drill (phase E), *writing* drill E3 revealed that `assert_safe_mount` — the
only guardrail deciding what can be mounted — reported itself working but still "accepted" three groups of dangerous targets
(the project's recurring bug pattern: a control says it is armed but enforces nothing). The v1.0.1 changelog overstated mount-guard
coverage; this release corrects it.

### Security

- **usrmerge symlinks escaped (`/bin`, `/sbin`, `/lib`)** — the guard resolved paths with `cd; pwd -P`, following symlinks
  to `/usr/bin` etc., while the refuse list contained only `/usr`; the physical path could therefore bypass the check and mount an
  entire system directory. It now checks both physical (`pwd -P`) and logical (`pwd -L`) paths — catching the name the user typed
  too, without false positives on normal projects such as `/var/www`.
- **Entire drives under `/media`, `/run/media`, `/cygdrive` escaped** — the old `/media/*/` and `/cygdrive/*/` patterns were dead
  code (`pwd` never ends in `/`, so they could not match). `/media/usb` and `/cygdrive/c` (an entire Windows drive) could be
  mounted. It now rejects based on the parent being `/media`, `/run/media`, or `/cygdrive`, while still allowing a project nested
  in the drive (`/media/usb/app`) and preserving the existing drive-letter rule under `/mnt` (manually created `/mnt/project` works).
- Added `/run` and bare `/run/media`, `/cygdrive` to the refuse list.

### Tests

- Phase E3 tests the 23 dangerous paths above plus 2 acceptance cases (normal project and project nested in a drive), guarding
  against both over- and under-refusal.
- `verify-isolation.sh` phases A–E all green (local exit 0, `enforced=4/7` on Docker Desktop 9p; CI on ext4 `enforced=7/7`).

### Known limitation

- The two-level udisks drive layout `/media/<user>/<label>` is not yet covered (cannot be structurally distinguished from a project
  nested in a drive) — recorded in `.ai/HANDOFF.md`.

---

## [1.0.1] — 2026-09-14

**Security release — all v1.0.0 users should upgrade**

The four security fixes below reached `main` after the v1.0.0 tag. Users on the v1.0.0 release did not receive them;
this release includes them in a usable tag.

### Security

- **Incident-report symlink redirection (medium)** — the monitor wrote to agent-writable directories (`/run/warden`, `/workspace`),
  so the agent could plant a symlink and redirect the write. In sentinel mode, the writer is root. All writes now use `O_NOFOLLOW`;
  if a symlink is found, evidence is saved under a name the agent cannot predict and `report_path_tampered` is recorded instead
  of dropping the report.
- **Terminal/log injection (low-medium)** — process names in `/proc/<pid>/cmdline` are attacker-controlled and could contain ANSI
  escapes to erase real lines and forge `[canary] all clear`. Control characters are now filtered before entering logs and reports.
- **Mount guardrail gaps (low)** — previously `$HOME` was blocked but `/home` was not. It now rejects `/home`, `/Users`, `/mnt`,
  `/media`, `/srv`, `/mnt/<drive>`, and `/cygdrive/<drive>`.
- **Writing through a dangling symlink at a canary path (low)** — added a `-L` check before seeding.
- **libpcre2 10.42-1 in both images (HIGH ×2: CVE-2026-86145, CVE-2026-89161)** — the underlying cause was that the Dockerfiles
  never ran `apt-get upgrade`, so images received security fixes only when Docker Hub rebuilt the base tag. Every build now installs
  pending security updates → `10.42-1+deb12u1` and the CI gate returned to 0.

### Changed

- Warden's venv is created with `--without-pip` — the monitor uses only the standard library and needs no package manager,
  removing the `pip`/`setuptools` CVEs, the only CVEs in components owned by AI Warden → **0** remain.
- CI: added gitleaks (scans full history) and Trivy (fails on HIGH/CRITICAL in OS packages or `/opt/warden`; agent dependencies
  are reported but do not gate).
- CI: `actions/checkout@v5` replaces v4, which used the retired Node 20 runtime.

### Fixed

- `docs/VERIFICATION.md` listed expected results for only 3 phases, missing phase D (sentinel drill) and the `--no-sentinel` option.
- A monitor comment still referred to `chmod 0400`, although the canary mode was already `0440`.

## [1.0.0] — 2026-09-06

Initial release of a zero-trust sandbox for AI coding agents that protects the host.

### Added

- **Hardened agent image** (`core/Dockerfile`) — Debian bookworm-slim + Node 20 + Python 3.11, preinstalled with Claude Code,
  Codex CLI, and Aider. Runs as password-locked `ai_user` (uid 1001), with no `sudo` in the image, and **all setuid/setgid
  bits removed from the image**.
- **Egress allowlist proxy** (`core/network/`) — Squid with a DENY ALL policy blocks IP literals, RFC1918/link-local destinations,
  cloud metadata, and ports other than 80/443. SSL-bump is intentionally omitted so the proxy does not become a collection point
  for API keys.
- **Network topology** (`docker-compose.yml`) — the sandbox is on an `internal: true` network, with no kernel-level route to the
  internet, rather than relying only on filtering.
- **Two-layer canary tripwire** (`monitors/canary_monitor.py`) — inotify(7) through `ctypes`, with no external library, detects
  `IN_OPEN`/`IN_ACCESS`, which `watchdog` cannot. The second layer is a separate `warden-canary-sentinel` container with no network
  and only `CAP_KILL`; it remains alive even if the agent kills the in-container monitor.
- **Capability probing** — measures whether the filesystem delivers inotify events when armed and reports `enforced=N/M`
  accurately rather than assuming it is watching.
- **Host CLI** (`scripts/warden-cli.sh`) — `assert_safe_mount()` rejects filesystem roots, entire drives, `$HOME`, and Warden itself.
  API keys are passed with `docker run -e NAME`, never through argv, `ps`, or shell history.
- **Verification suite** (`scripts/verify-isolation.sh`) — 4 phases: 31 self-tests, breach drill (expects exit 99), fail-closed drill
  (expects exit 78), and sentinel drill (kill the in-container monitor first; the breach must still be caught).
- **Cursor / VS Code Dev Container** (`devcontainer/devcontainer.json`)
- **Ignore files for every tool** — `.aiignore` is the source of truth, mirrored to `.claudeignore`, `.cursorignore`, `.aiderignore`,
  `.hermesignore`, `.cometignore`, and `.codexignore` (`make sync-ignores`).
- **CI** (`.github/workflows/ci.yml`) — ShellCheck, Hadolint, checks that `warden_internal` remains `internal`, checks that the
  allowlist has no exfiltration relay, checks that ignore mirrors have not drifted, and runs the full suite on real ext4,
  proving the `enforced=7/7` claim on Linux that Docker Desktop cannot prove.

### Fixed during development

These bugs were found by **running the system**, not by reading code. Each had the same shape: a control reported that it worked
without enforcing anything.

- The tripwire was completely silent on Docker Desktop bind mounts — `inotify_add_watch()` succeeded on 9p but never delivered
  events, and `noatime` prevented the atime fallback. Fixed with a named-volume vault + real capability measurement.
- The sentinel lacked `CAP_KILL` in its effective set (`--cap-add` only adds to the bounding set), so it got `EPERM` exactly when
  it needed to kill a process.
- The sentinel could not read the canary because root under `--cap-drop=ALL` lacks `CAP_DAC_OVERRIDE`; fixed with group permissions
  instead of granting another capability.
- The sentinel armed about 10 seconds after the agent, leaving a window where an agent that killed the in-container monitor could
  act without being watched; fixed with a two-way handshake through the vault.
- A breach detected by the sentinel ended with the agent's exit code instead of 99, making the "99 = breach" contract false exactly
  when the second layer worked.
- Incident reports attributed the breach to Warden itself because the sentinel's argv contained the canary name.
- `die` inside `$(...)` exited only the subshell, allowing the mount guardrail to be silently bypassed.
- Squid refused to start when the allowlist contained both a wildcard and one of its own subdomains.
- Compose rejected networks created with `docker network create` (no label).
- Git Bash paths reached the daemon as `D:\d\...`.
- `watchdog` was installed and described as a "secondary detector" even though it was never used.

### Known limitations

Documented plainly in [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) §4 — not hidden:

- Does not prevent kernel-level container escapes (use rootless Docker / gVisor as additional layers).
- Does not prevent leakage through a destination that is itself on the allowlist.
- On Docker Desktop, canaries directly in a bind mount cannot be enforced (`enforced=4/7`) — measured and reported accurately at
  runtime; Linux achieves `7/7`.

[1.0.1]: https://github.com/mntoyg/AI-Warden/releases/tag/v1.0.1
[1.0.0]: https://github.com/mntoyg/AI-Warden/releases/tag/v1.0.0
