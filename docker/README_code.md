# Zalo AI Challenge 2026 – DataMate – team Amadeus

Image: `zaic2026_datamate_amadeus:final` (linux/amd64). Entry point: `bash /code/predict.sh` (no arguments).

## Run

```
docker run --rm --gpus '"device=0,1"' --network none --shm-size=16g \
  --entrypoint bash -v /path/to/test:/data:ro -v /path/to/output:/result \
  zaic2026_datamate_amadeus:final /code/predict.sh
```

Outputs:
- `/result/submission.jsonl` – one line per question. It is rewritten after every business (rule pass) and again
  after every business in the model pass, so answers are saved early if the run is stopped.
- `/result/logs/questions.jsonl` – one JSON record per question: `id`, `answer`, `elapsed_ms`, `thinking`,
  `code`, `inputs`, `output`, plus `source`, `timing_ms`, `calls` (every executed call in order) and
  `model_calls` (raw model output for questions sent to the model).
- `/result/logs/run_meta.json` (model loading time, totals), `/result/logs/run.log` (console),
  `/result/logs/llama_server.log` (llama.cpp server log), `/result/logs/*_checkpoint.json` (raw per-question state).

All settings are fixed inside the image (env in the Dockerfile); nothing has to be changed by the organizers.
No answers, question IDs or business IDs are hard-coded.

## Approach

1. **Read data.** For every business in `/data/data/<business_id>/` the CSV / XLSX / SQLite files are normalised
   into one SQLite database in `/tmp/dm_cache` (`datamate/` adapters: column/sheet aliases, Vietnamese and English
   headers, dates, money). `/data` is never written.
2. **Rule engine + SQL (main solver).** `pipeline/common.py::predict_one` parses the Vietnamese question
   (slang/typo normalisation, relative dates against `as_of_date`, `calendar.csv` for lunar dates / Tết), picks a
   question kind, builds SQL from templates and runs it on the SQLite database. The SQL / detail is logged in
   `output.detail`. Guards (`intent_guard`, `strict_guard`, health checks of the data) turn doubtful cases into
   `abstain`; questions the data cannot support become `unanswerable`.
3. **Answer gate.** `config/gate.json` lists the question kinds allowed to answer; other kinds abstain
   (wrong answers are penalised). The gate was chosen from precision on the train split only.
4. **Small language model.** Questions still abstained are rewritten by Qwen3-4B into canonical wording
   (`pipeline/llm_rewrite.py`, prompt `p1`, greedy decoding, thinking disabled). The rewritten question goes back
   through the same rule engine; the answer is kept only if `llm_guard`, the gate and `cross_guard` (the original
   question must be compatible with the new kind) all accept it. The model never produces the number itself.
   If the GPU binary cannot start, the CPU build of llama.cpp is used; if the model cannot start at all the
   rule-only answers are written (no crash).

Reproducibility: rules are deterministic; the model uses temperature 0, top_k 1, seed 0, one request at a time.
llama.cpp output can still differ slightly between machines (CPU instruction sets / GPU kernels). Observed:
two CPU-only runs of this pipeline on the 1,000 public questions on different GitHub runners gave 742 and 743
answered questions – 1 of 1,000 answers differed (a different model rewrite of one question).

## Models

| name | source (fixed revision) | original release | license | parameters |
|---|---|---|---|---|
| Qwen3-4B, GGUF Q4_K_M | https://huggingface.co/Qwen/Qwen3-4B-GGUF, revision `bc640142c66e1fdd12af0bd68f40445458f3869b`, file `Qwen3-4B-Q4_K_M.gguf` (2,497,280,256 bytes, SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`) | 2025-04-29 (Qwen3 series) | Apache-2.0 | 4.0B |

Total parameters of all inference models: 4.0B (≤ 15B). Not fine-tuned. Weights are inside the image at
`/code/models/`. Runtime: llama.cpp release `b12398` prebuilt binaries in `/code/llama/{cuda,cpu}`.

## Data

- Provided train split only (3,000 questions, 30 businesses, organizer files dated 2026-10-25), packaged in
  `/code/training_code/data/train/` together with `answers.jsonl`. No external datasets.
- No model training and no synthetic training data. The train split was used to develop the rules and to choose
  the gate and the prompt. Details, logs and checksums: `/code/training_code/README.md` and
  `/code/training_code/data_manifest.json`.

## Folder layout

`/code` is a symlink to `/app`.

| path | content |
|---|---|
| `/code/predict.sh` | entry point |
| `/code/pipeline/` | question pipeline, model step, `predict.py` |
| `/code/datamate/` | data adapters, rule planner, SQL templates |
| `/code/config/` | `gate.json`, vocabulary |
| `/code/models/` | Qwen3-4B GGUF weights |
| `/code/llama/` | llama.cpp binaries (CUDA 12.8 and CPU) |
| `/code/requirements.txt` | Python dependencies |
| `/code/training_code/` | evidence: data, scripts, logs, manifest |
