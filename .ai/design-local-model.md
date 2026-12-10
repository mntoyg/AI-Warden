# Design — local self-trained model for aider (implemented v1.1.0, 2026-09-26)

> **Status 2026-09-26 (session 10): GPU (M7) enabled in v1.2.0** — `WARDEN_MODEL_GPU=1` uses
> `server-cuda-b10991` (`sha256:d4bdfe78…`) + `--gpus all` for the model container only; require
> The log must show `offloaded N/N layers to GPU` (`-lv 4`), otherwise startup is refused. A CUDA image can report healthy without a GPU and silently run on CPU (phase J). Measurements with the official, untuned Qwen2.5-Coder-1.5B-Instruct `q8_0` (1.89 GB) at ctx 8192: CPU generation 11–14 tok/s, prompt 41–83 tok/s, peak RAM 2.29 GB → **`WARDEN_MODEL_MEMORY=4g` is sufficient** (answering the HANDOFF measurement request); GPU generation 54–71 tok/s, prompt 3060 tok/s, VRAM 1.95/4 GB → 1.5B q8_0 + 8k ctx **fits an RTX 3050 4 GB** (the §3 estimate was correct). Remaining: a model actually trained on Colab.

> **Status 2026-09-26 (session 9): the AI Warden side is implemented** — `WARDEN_MODEL_MANIFEST=... warden-cli.sh
> run <ws> aider-local`, entrypoint `WARDEN_EGRESS=none`, drills in phase I (12 checks, public model
> `stories260K.gguf`). Differences from the design below: (1) **fully offline** — the agent is not on `warden_internal`;
> (2) each session gets its **own network** (`<container>-net`, internal), rather than sharing one `warden_model`
> network, so sessions cannot see one another's model; (3) alias = `warden-local`; (4) **CPU only** (M7/GPU
> had not been proven, so it was not enabled); (5) a guard requires the manifest to be outside the workspace (otherwise the agent can change both the model
> and its hash). Remaining owner task: train on Colab T4 and put the GGUF + manifest outside the workspace.

> **Status:** Design only (2026-09-16, session 7) — **do not write AI Warden code before recording the demo
> 2026-09-21** and do not touch the demo's `ai-warden/agent:latest`. Every item below not marked
> **verified** is still an assumption that must be proven by running it.
>
> **Update 2026-09-16 (later):** The owner wanted to train through the **OpenAI fine-tuning API** using available credits
> instead of Colab, but OpenAI's official documentation said the platform was "no longer accessible to new users"
> and this account had 0 fine-tuning jobs — **awaiting the owner's decision** (see HANDOFF Next steps #2). The approach in
> this document remains a fallback; the notebook side has been built and smoke-tested.
>
> **Decision made 2026-09-26 (session 9):** The owner selected **(b) Colab LoRA → local GGUF** as described here.
> The demo was postponed with no date, so there is no freeze — AI Warden work may start according to §5, while phases A–G and
> `demo.sh --auto --agent codex` must remain green throughout (see HANDOFF Next steps #1).
>
> **Change to §3 (owner decision 2026-09-26, after testing):** the agent is **no longer on `warden_internal`** —
> local-mode sessions use a private internal network containing only the agent and model and are **fully offline**. Code cannot
> leave the machine by design (M3 no longer depends on Squid logs). Tested: aider → llama-server
> responded in 5 seconds while both the proxy and `1.1.1.1:443` were unreachable; accepted side effect: pip/npm/git
> cannot access the internet in this mode. Also verified: `docker run` accepts two `--network` options (Docker 29.8),
> llama-server can run as `65534:65534` with `--read-only --cap-drop=ALL`, and `--no-webui --no-slots`
> makes `GET /` return 404, `/slots` return 501, and `POST /props` return 501 (`GET /props` still returns 200 — read-only).

## 1. Decisions (owner call 2026-09-16)

| Question | Decision |
|---|---|
| Where the model runs | **B: On this machine** in a `warden-model` container with no internet access — not an endpoint on Colab through a tunnel |
| Which agent | **aider** (OpenAI-compatible base URL) |
| When | Design now; implement after the demo |
| Notebook + training data | Separate **private** repository (its name and path are in the owner's memory and are not included in this public repository) |

Option A (Colab + tunnel) was rejected because the URL changes every session, workspace code would leave the machine,
and **allowlisting tunnel-service wildcards (`.ngrok-free.app`, `.trycloudflare.com`) opens an exfiltration path
to anyone's tunnel**. If option A is reconsidered, first add a guard that rejects these wildcards in `whitelist_domains.txt`.

## 2. Facts About This Machine (verified 2026-09-16)

- GPU: `NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB`, driver 610.88; Docker runtimes include `nvidia`.
- Docker VM: 12 CPUs, ~15.5 GiB RAM.
- Agent image: `aider 0.86.2`, `codex-cli 0.156.1` (v1.0.5 build); `NO_PROXY=localhost,127.0.0.1,::1,warden-egress-proxy`.
- Lab pipeline (**verified with a CPU smoke test**): the entire notebook ran successfully (latest smoke: LoRA 3 steps,
  loss 2.2305) → merge → GGUF `q8_0` 144.8 MB → `ghcr.io/ggml-org/llama.cpp:server`
  (`sha256:79903855d3de…`) loaded the file under `--read-only --cap-drop=ALL
  --security-opt no-new-privileges:true` + a `:ro` model mount, and responded to `/health` and
  `/v1/chat/completions`
- The `llama.cpp:server` image runs as **root** (`Config.User` is empty), with entrypoint `/app/llama-server`.
- Defaults from `llama-server --help` (digest above): Web UI **enabled**, `/slots` **enabled**,
  `POST /props` disabled, `--slot-save-path` disabled, `--tools` absent (available tools include `read_file`,
  `file_glob_search`, `grep_search`, … — "do not enable in untrusted environments"),
  MCP proxy disabled, router mode (`--models-dir`) disabled.

## 3. Architecture

```
                 warden_internal (internal: true)          warden_model (internal: true, NEW)
 squid proxy ◄──────────── agent (aider) ───────────────────────► warden-model (llama-server)
    │                        uid 1001                                 no proxy, no route out
    ▼ allowlist only         NO_PROXY += warden-model                 model *.gguf mounted :ro
```

- `warden-model` is on the new `warden_model` network **only** — not on `warden_internal`
  so it cannot reach Squid (if it shared a network with the proxy and were compromised, it could reach the internet like the agent).
- The agent joins two networks (Docker 29.8 is expected to accept multiple `--network` options in `docker run` — **must be verified**).
- Specify server flags explicitly: `--no-webui --no-slots`, and **do not enable** `--tools`,
  `--mcp-servers-*`, `--ui-mcp-proxy`, `--props`, `--slot-save-path`, `--models-dir`, `--lora`
  Do not pass external `LLAMA_ARG_*` environment variables into the container.
- Harden like the sentinel: `--read-only --cap-drop=ALL --security-opt no-new-privileges:true`,
  Try running as non-root (`--user 65534:65534`) — **prove that llama-server still works**;
  set memory/pids limits; enable GPU with `--gpus all` + the `:server-cuda` image (or CPU if there is no GPU).
- **Pin the image by digest**, not a floating tag.
- Before startup, the GGUF SHA-256 must match `gguf_sha256` in the notebook-generated manifest.
  A mismatch means neither the model nor agent starts (exit 78) — the GGUF parser has had vulnerabilities.
- Lifecycle matches the sentinel: start per session and run `docker rm -f` at exit, including exit codes 0, 78, and 99.
- aider: `aider --model openai/warden-coder --openai-api-base http://warden-model:8080/v1`
  A 1.5B `q8_0` model (~1.6 GB) + context 8192 should fit in 4 GB VRAM (**estimate; must be measured**).

## 4. Additional Threat Model

| # | Threat | Control | Drill (write first; must FAIL on the old code) |
|---|---|---|---|
| M1 | Agent compromises llama-server and uses it to access the internet | `warden-model` is on `warden_model` only; no proxy or route | From the `warden-model` netns, connections to `warden-egress-proxy:3128` and an external IP must both fail |
| M2 | GGUF file is replaced or malicious | SHA-256 must match the manifest before startup | Change 1 byte in the file → exit 78; no container is created |
| M3 | **Local model is claimed, but code is silently sent to the cloud** (recurring bug pattern) — `api.openai.com` is allowlisted and aider uses `OPENAI_API_KEY` | Local-mode sessions **do not forward** `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`/`GEMINI_API_KEY` | Export a real key on the host → run a local session that gets a real answer → Squid access log must show no CONNECT to `api.openai.com`, `api.anthropic.com`, or `generativelanguage.googleapis.com` |
| M4 | Agent uses server endpoints to read files, change settings, or switch models | §3 flags + `:ro` model mount | From the agent: `POST /props`, `GET /slots`, and `GET /` (Web UI) must be refused or return 404 |
| M5 | Model container remains after the session ends (especially after breach 99) | Remove it in a trap, like the sentinel | No `warden-model` container remains after exit 0 or 99 |
| M6 | llama-server gets excess privileges | Hardening flags + non-root | `CapEff=0`, `NoNewPrivs=1`, read-only rootfs, uid ≠ 0 |
| M7 | GPU passthrough increases the attack surface to the host driver | Accepted and documented; opt-in per run, GPU for the model only; CPU by default | Phase J (v1.2.0): complete offload or refusal; agent has no device |

Note: Traffic between the agent and model **does not pass through Squid**, so it is not in the access log —
the llama-server log is the only record for this path. Canaries continue to work as before
(the model container does not mount the workspace).

## 5. Post-Demo Work Sequence

1. Add M1–M6 drills as a new phase in `verify-isolation.sh` → run them against the existing code and require failure.
2. Verify each §3 assumption with the smallest experiment (multiple `--network` options, non-root, real GPU + VRAM,
   aider ↔ llama-server) before writing `warden-cli.sh`.
3. Implement `warden-cli.sh run <ws> aider-local --model-manifest <path>`: verify SHA-256 → start model →
   start agent (do not forward cloud keys) → cleanup.
4. Update THREAT_MODEL + VERIFICATION + README (in Thai) — every quoted output must come from a single run.
5. Treat this as a feature → **v1.1.0** (not a patch) after CI passes on the tag.
