# notebook/ — Our Own Model

# Goal: Fine-tune our own small code model (Qwen2.5-Coder-1.5B, LoRA) and run it in AI Warden
through `aider-local` offline, without paying for an external API. The AI Warden side has been ready since v1.1.0/v1.2.0
(`WARDEN_MODEL_MANIFEST=... ./scripts/warden-cli.sh run <ws> aider-local`, GPU with `WARDEN_MODEL_GPU=1`)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mntoyg/AI-Warden/blob/main/notebook/collect_data.ipynb)
— Click it, then select Runtime → Run all (no changes needed to the defaults: AI-Warden repository + 3,000 Magicoder examples → Google Drive).

| Step | File | Status |
|---|---|---|
| 1. Collect data | [`collect_data.ipynb`](collect_data.ipynb) + [`collect/`](collect/) | **Ready to use** (2026-10-08) |
| 2. Train LoRA → merge → GGUF + manifest | [`train.ipynb`](train.ipynb) + [`train_utils.py`](train_utils.py) ([Open in Colab](https://colab.research.google.com/github/mntoyg/AI-Warden/blob/main/notebook/train.ipynb), T4 GPU) | **Written, not yet run on a GPU** (2026-10-08) |
| 3. Run in AI Warden | `aider-local` | Ready |

## Privacy Rules (this repository is public)

- Code in `notebook/` may be committed — **data must never be committed**. `notebook/.gitignore` excludes `data/`, `outputs/`,
  `*.jsonl`, `*.gguf`, and `conversations.json`. If `git status` shows data files, stop first.
- On Colab, save outputs to Google Drive (`USE_DRIVE = True` by default).
- Every record passes through `redact()` before writing: OpenAI/Anthropic/GitHub/AWS/Stripe/Slack/HF/Google keys, JWTs,
  private keys, email addresses, and literal values such as `password = "..."` / `API_KEY=...`
  — anything in training data can be reproduced verbatim by the model. Notebook step 6 scans the output again.
- GitHub tokens (for private repositories) are requested with `getpass`, are not displayed or stored, and are
  immediately removed from the clone's remote configuration.
- For public datasets, the license is read from the dataset card **at runtime** and must be on the allowlist
  (`apache-2.0`, `mit`, `bsd-*`, `cc0-1.0`, `cc-by-4.0`, `odc-by`) or the dataset is rejected.

## Data Format

One line is one chat-format example (compatible with the Qwen chat template and TRL's `SFTTrainer`):

```json
{"messages": [{"role": "system", "content": "You are a careful coding assistant. ..."},
              {"role": "user", "content": "Repository: AI-Warden\nMake this change:\nfix(cli): ..."},
              {"role": "assistant", "content": "```diff\n...\n```"}],
 "source": "git:AI-Warden", "meta": {"commit": "60b530c1a2b3", "files": ["scripts/warden-cli.sh"], "redactions": 0}}
```

Outputs: `train.jsonl`, `val.jsonl` (5%), and `manifest.json` (counts per source, discarded duplicates, and each file's SHA-256).

## Data Sources

| Module | Input | Samples Produced |
|---|---|---|
| `collect/from_git.py` | Git repository | Commit message (without trailers or author name/email) → code file diffs (≤ 6,000 characters) |
| `collect/from_files.py` | Project directory | Markdown heading → content; Python docstring / comment above Bash function → code |
| `collect/from_chats.py` | `conversations.json` | Conversations exported from Claude or ChatGPT (code-containing messages only by default) |
| `collect/from_hf.py` | Hub dataset ID | Question–answer pairs with optional language filtering (presets: Magicoder-OSS-Instruct-75K, self-oss-instruct-sc2) |

## Run Outside the Notebook

```bash
cd notebook
python3 -m collect.build --out data --git ~/code/AI-Warden --files ~/code/AI-Warden \
    --chats ~/exports/claude/conversations.json \
    --hf ise-uiuc/Magicoder-OSS-Instruct-75K --hf-limit 3000 --hf-langs python,shell
python3 -m unittest discover -s . -p 'test_*.py'      # stdlib only, no network
```

## Training (`train.ipynb`)

- Qwen2.5-Coder-1.5B-Instruct (Apache-2.0), LoRA r=16 on every projection, float32 + fp16 autocast (T4 does not support bf16),
  and examples longer than `MAX_LEN` are **discarded** (not truncated, because truncation can remove the answer).
- `SMOKE = True` (default) runs 30 steps on 200 examples to exercise the full pipeline → set `SMOKE = False` after it passes.
- Before training, `verify_dataset` checks the data SHA-256 against the collection-time `manifest.json`.
- Output: `<name>-q8_0.gguf` + `manifest.json` checked by AI Warden — the test reads the **actual** manifest parsing line from
  `scripts/warden-cli.sh`; if either side changes, the test fails rather than merely recording a first run.
- TRL arguments that changed names between versions (`max_seq_length`/`max_length`, `tokenizer`/`processing_class`,
  `evaluation_strategy`/`eval_strategy`) are selected based on the installed version — versions are not pinned to potentially stale values.

## Measured Results (2026-10-08, session 13)

- All 18 tests passed (14 collect + 4 train_utils) and **failed when `redact()` was made a no-op** (4 tests failed) or when
  `gguf_sha256` was renamed in the manifest (failure) — the tests exercise the guards.
- Ran every notebook cell against this repository (outside Colab, HF disabled): 215 records (142 docs, 57 code, 16 Git —
  this clone is shallow with 84 commits); the second scan reported `secret-shaped strings left: 0`.
- **Not yet tried:** `train.ipynb` on a real GPU (no GPU in the cloud session) — first run with `SMOKE = True`;
  downloading from Hugging Face (the cloud session's proxy blocked huggingface.co); and
  exporting real chats (tested with a file of the same format) — try these on Colab for the first run, see steps 4 and 6.
