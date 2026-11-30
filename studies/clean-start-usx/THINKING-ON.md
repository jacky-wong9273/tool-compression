# Thinking-on full fly, local

Same study as the thinking-off full fly, with thinking on. 3,127 scoring questions, 14 categories, 111 memory prerequisites, 3,238 conversations, 12,952 slots. Arms U, S, X, SX. SX is exact S, then X. Editors `s-rules-2026-11-27` and `x-rules-2026-11-27`. Model `deepseek-flash` (served as DeepSeek-V4.1-Flash-1017). Do not send `deepseek-v4-flash`. Rate card `deepseek-flash-2026-11-25`. `official_settlement` is false. This sheet does not start the fly and does not call the provider.

The thinking-off fly stays on `deadline-20s-retry-60s-skip` and its own ceiling. Do not point this fly at a thinking-off directory. That includes `live-53204afc` and `live-ae57892d`. Resume only a thinking-on directory you started with the command below.

## 1. Setup once

Linux or macOS, Python 3.11+. From a fresh checkout of this branch:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
git clone https://github.com/ShishirPatil/gorilla "$HOME/gorilla"
git -C "$HOME/gorilla" checkout 6ea57973c7a6097fd7c5915698c54c17c5b1b6c8
python -m pip install -e "$HOME/gorilla/berkeley-function-call-leaderboard"
```

MiniLM, once, while the network is allowed. The live shell must not download it:

```bash
python -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2', revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41')"
```

`sentence_transformers`, `faiss`, and `numpy` must import. The live command checks that snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` is in the local Hugging Face cache (`HF_HOME` / `HF_HUB_CACHE` if you set one, otherwise `~/.cache/huggingface/hub`).

## 2. Ceiling

There is no default and no floor. The thinking-off figure $68.54 does not apply. Reasoning tokens are billed inside output and are not added again. Off-peak, per 1M tokens: cache-miss input $0.15, cache-hit $0.003, output $0.60. Peak is double, Monday–Friday 09:00–12:00 and 14:00–18:00 HKT, half-open. Friday 18:00 and weekends are off-peak.

```bash
export CEILING_USD='<USD>'
export OUT="$HOME/clean-start-thinking-on"
export BFCL_ROOT="$HOME/gorilla"
```

Replace `<USD>` with the ceiling you choose. `OUT` must be a new empty directory. Create the parent only:

```bash
mkdir -p "$(dirname "$OUT")"
```

## 3. Key

Do not commit, echo, or log the key. The environment variable wins. An empty variable is not a key. If it is unset, the gitignored file is read. `studies/clean-start-usx/.secrets/` is gitignored.

```bash
export DEEPSEEK_API_KEY='<your key>'
```

Or, with the variable unset:

```bash
mkdir -p studies/clean-start-usx/.secrets
chmod 700 studies/clean-start-usx/.secrets
umask 077
printf '%s\n' 'DEEPSEEK_API_KEY=<your key>' > studies/clean-start-usx/.secrets/deepseek_api_key
chmod 600 studies/clean-start-usx/.secrets/deepseek_api_key
```

## 4. Start

Every live shell:

```bash
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
unset SERPAPI_API_KEY
```

Optional dry plan. No key and no socket. Expect `slots_total` 12952, `thinking_modes_authorized` `["on"]`, policy `deadline-180s-retry-300s-skip`, `provider_contacted` false:

```bash
python -m tool_compression.clean_start run --full --thinking on \
  --memory-prereqs matched --ceiling-usd "$CEILING_USD" \
  --out /tmp/thinking-on-plan
```

Live start. A fresh start is refused during a peak window, and before 2026-11-27 18:00 HKT. Exit 0 means complete, 1 means stopped (resume it), 2 means refused before a request.

```bash
python -m tool_compression.clean_start run --full --live --authorize-live \
  --thinking on --memory-prereqs matched --ceiling-usd "$CEILING_USD" \
  --bfcl-root "$BFCL_ROOT" --out "$OUT"
```

## 5. Resume

Same checkout, same directory, same ceiling. Allowed during peak. The ceiling still applies. This refuses a thinking-off `run.json`.

```bash
python -m tool_compression.clean_start run --full --live --authorize-live \
  --thinking on --memory-prereqs matched --ceiling-usd "$CEILING_USD" \
  --bfcl-root "$BFCL_ROOT" --out "$OUT" --resume
```

Check without sending or writing:

```bash
python -m tool_compression.clean_start run --full --resume \
  --thinking on --memory-prereqs matched --ceiling-usd "$CEILING_USD" \
  --out "$OUT"
```

`--continue-from` does not carry a thinking-off ledger. After a stop, use `--resume` on this directory.

Score when you want accuracy. No provider call. Skipped slots have no result line. Total tokens are prompt plus output in `bills.jsonl`. Reasoning tokens sit inside output.

```bash
python -m tool_compression.clean_start evaluate \
  --out "$OUT" --bfcl-root "$BFCL_ROOT" --thinking on
```

## What differs from the thinking-off fly

- Request body: `model` `deepseek-flash`, `temperature` 0.001 (sent, ignored while thinking), `thinking` `{"type": "enabled"}`, tools when the case has them. No `max_tokens`. `reasoning_effort` is not sent; the server default effort is high. Later tool turns send the previous `reasoning_content` back, which the provider requires when tools are present.
- Deadline: `deadline-180s-retry-300s-skip` (180 s, then one 300 s retry, then skip and record). Thinking-off stays `deadline-20s-retry-60s-skip`. Archived thinking-off answers finished within 10.8 s, so 20 s meant "queued". A thinking request writes a chain of thought first, and blank keep-alive lines hold the connection open, so 20 s would cut working requests. 180/300 is not a measured tail of this catalogue. It is under the provider's 10-minute close for a request whose inference has not started.
- No dollar floor. You pass `--ceiling-usd`.
- Fresh out. Never `--resume` a thinking-off ledger.
