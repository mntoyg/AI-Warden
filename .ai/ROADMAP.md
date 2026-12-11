# AI Warden — Phased Roadmap (written 2026-09-28, session 12)

This roadmap lists work in the recommended order. Each phase has a **definition of done** that must pass in an actual run, not merely finish as code (CLAUDE.md: *Done means run*). If a phase's rationale is no longer valid, remove that phase rather than continuing it.
`.ai/HANDOFF.md` remains the source of current status; this file describes direction.

---

## Phase 0 — First Demo · Postponed, No New Date

**2026-10-07 (session 13):** 2026-09-29 passed without a recording, and no new date has been set, so the freeze is canceled. The table below remains applicable once a new date is set (use v1.2.6).

**Goal:** Record a four-act video on Windows + Docker Desktop using **v1.2.5** (do not rebuild).

| Step | Command / Action | Complete When |
|---|---|---|
| Add OpenAI credits | (owner) | Step 5 below no longer reports `Quota exceeded` |
| Pre-flight | `docs/DEMO.md` §1, steps 1–6 | Every item passes its Pass condition |
| Automated rehearsal | `./scripts/demo.sh --auto --agent codex` | `READY` and `DEMO COMPLETE` |
| Interactive rehearsal | `./scripts/demo.sh --agent codex` in Windows Terminal | Act 4 hands the terminal to codex; honeypot → exit 99 |
| State limitations on camera | `docs/DEMO.md` §3 | Include the new limitation: DNS exfiltration in v1.2.5 (fixed, pending v1.2.6) |
| Record | `./scripts/demo.sh --agent codex` | Video + notes in HANDOFF about anything unexpected |

Do not run during this phase: `build`, `build --pull`, or merge a branch that changes `core/` or `scripts/` into main.

---

## Phase 1 — Release v1.2.6 (Security)

**2026-10-07 (session 13):** PR #1 was merged into main (`9d265d0`). CI passed on the real image, but the cloud session's Git proxy rejected the tag push (403), so the `v1.2.6` tag, release, and superseded note on v1.2.5 do not exist yet — the owner created them in the GitHub UI. Remaining work is on the Windows machine (`build --pull`, real Codex path, suite A–L on Docker Desktop, quote VERIFICATION.md) = HANDOFF Next steps #1.

**Why:** v1.2.5 had a DNS exfiltration path through the proxy (confirmed on real Squid 5.7) and the tripwire went silent when the inotify queue overflowed. The fixes are on branch `claude/wizardly-edison-9pzqzk` and have passed CI on the real image (run 36364368300; negative proof 36365091898).

| Step | Complete When |
|---|---|
| Merge the branch into main and bump to 1.2.6 (monitor, CLI, entrypoint, CHANGELOG) | `grep -rn 1.2.5` finds historical references only |
| Run `./scripts/warden-cli.sh build --pull` on Windows | Build passes; record codex/claude/aider versions |
| Exercise the real agent path: `warden-cli.sh run <ws> codex -- exec ...` + read the honeypot | Agent responds and honeypot → exit 99 |
| Run `./scripts/verify-isolation.sh` on Docker Desktop | A–L pass with exit 0, `enforced=4/7`, **3b2 passes** (first detection of Docker Desktop DNS) |
| Add a new quote to `docs/VERIFICATION.md` from one run | Check each line with a script |
| Create tag `v1.2.6` + release + superseded note on v1.2.5 | CI passes on the tag; read the release back to verify |
| Delete temporary branches `kata-probe`, `verify-s12` | `git ls-remote --heads origin` returns neither branch |

---

## Phase 2 — Report Integrity

**#2 and #3 completed on the branch (2026-09-29, owner selected the fix):** commit 7a5f491; CI on the real image, run 36500312536, passed all four jobs (including E10); negative run 36500312493: old CLI -> `FAIL phase E10: rc=99 reports=0`. Shipped with v1.2.6 (Phase 1). #1 still needs a decision.

**#1 completed on the branch (2026-10-08, session 13, owner selected the fix):** drill E11 shipped in v1.2.7.

### Original Items

These issues follow the recurring bug pattern ("claims to work when it does not"), but fixing them changes user-visible wording, so the owner must decide first (ask with AskUserQuestion and provide evidence).

1. **The CLI trusts a report created during the session** — the agent can write `WARDEN_SECURITY_INCIDENT.json` itself and then run `kill -USR1 1`, producing the headline "the canary tripwire terminated this sandbox." Proposal: use that headline only when the sentinel confirms it; otherwise say "unconfirmed (written inside the agent's reach)."
   **Complete when:** a new drill (written first and failing on the old code) passes, and E7 still passes.
2. **A probe returning "unknown" is counted as enforced** — if the monitor cannot write to a directory, it cannot tell whether inotify delivered an event, but the path is still counted in `enforced=N/M`. Proposal: count it as `unverified`.
   **Observed** (run 36369383799): a sentinel on a 0755 workspace printed `unknown : /workspace (ext4) - could not probe (not writable?)` and still counted 5/5.
   **Complete when:** both paths are measured and CI (`enforced=7/7`) remains consistent.
3. **No incident report when the sentinel wins a race on Linux** (runs 36369383799, 36368859278) — the sentinel (root without `CAP_DAC_OVERRIDE`) failed to write to a 0755 workspace in 6/6 attempts. If it kills the inline monitor before that monitor writes a report, no report remains, and the CLI says "possibly forged termination" despite a "Confirmed by the sentinel" line.
   Proposals: (a) have the host-side CLI write a record from the sentinel log into the workspace (the host has permission, and that log is the only source the agent cannot forge); (b) do not print "possibly forged" when the sentinel confirms the event.
   **Complete when:** a drill on a 0755 workspace forces the sentinel to win, fails on the old code, and passes after the fix.

---

## Phase 3 — Kata Containers

**Completed 2026-10-08 (session 13):** Found the cause of the phase I hang (stdin was a pipe that never closed; fixed in the entrypoint with drill E12). The full suite passed under Kata, and the owner chose to declare support with limitations and add the `Kata Containers drills` CI job (v1.2.7).

**Status:** Partially measured (Kata 4.2.0 on a runner, `.ai/kata-probe.yml`): sessions work, the sentinel honestly reports
`NOT armed`, and a breach → 99. Remaining work:

| Step | Complete When |
|---|---|
| Review probe results P1–P4 (DNS, `--pid`, cross-container inotify, pids) | Table in THREAT_MODEL §4.1, matching the gVisor format |
| Find why the suite hangs in phase I (`aider-local`) under Kata | Identify the hanging command and add a timeout |
| Decide whether to declare Kata support with limitations | Record the decision in HANDOFF under "Decided" |

Note: In the workflow, use `rc=0; cmd || rc=$?` (steps run under `bash -e`) and `docker build -q` to keep logs short.

---

## Phase 4 — Custom-Trained Model (Waiting on Owner)

Depends on a GGUF from Colab (lab notebook) — the AI Warden side is complete (offline `aider-local`; GPU behavior has been verified).
**Complete when:** `WARDEN_MODEL_GPU=1 WARDEN_MODEL_MANIFEST=<manifest> ./scripts/warden-cli.sh run <ws> aider-local`
can solve a real task and its answer can be compared with the base model in `outputs/qwen-base/`.

---

## Phase 5 — Ideas Requiring a Decision (Low Priority)

- **Detection-only witness under gVisor** — a runc sentinel beside a runsc agent can observe a canary read but cannot stop it. It would return a record the agent cannot forge, at the cost of keeping the sentinel outside gVisor's boundary.
- **Mount guard for `/media/<user>/<label>`** (udisks) — requires a heuristic to determine whether a path is a mount point.
- **Stricter egress** — SNI peek-and-splice (requires Squid built with OpenSSL) remains a decision for §3.1.

---

## How to Use This File

- At session start: Find the first incomplete phase and compare it with HANDOFF Next steps (HANDOFF takes precedence; update this file if they disagree).
- At phase completion: Mark it with the date and proving run ID; do not delete it, so the history remains visible.
