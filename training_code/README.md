# training_code – team Amadeus (DataMate)

**No model training or fine-tuning was performed, and no synthetic training data was generated.**
Qwen3-4B is used as released (GGUF Q4_K_M, see `/code/README.md`). The only artefact derived from data is
the answer gate `config/gate.json` (which question kinds may answer), chosen from the train split.

## Contents

| path | content |
|---|---|
| `data/train/` | organizer train split: `questions.jsonl` (3,000), `answers.jsonl` (3,000), `data/<business_id>/` (30 businesses), `rulebook.md`, `calendar.csv` |
| `src/evaluate_train.py` | runs the pipeline on train, writes per-kind precision and a gate (`--min-precision 0.50 --min-support 5`, business `biz_129` excluded because it was used to write the first rules) |
| `src/tune_gate.py` | leave-one-business-out check of gate thresholds |
| `src/s131_eval_rewrite.py`, `src/s144_eval_xguard.py` | measure the Qwen3-4B rewrite step (prompt p1 vs p2, with/without `cross_guard`) on train |
| `src/s151_eval_ci_train.py` | scores a full Docker run on train |
| `src/score_train.py` | scorer usable inside the image |
| `train.sh` | re-runs the packaged pipeline on `data/train` and scores it (verification) |
| `configs/inference_settings.json` | fixed model / decoding settings |
| `configs/gate_final.json` | gate used by the image (= `/code/config/gate.json`) |
| `configs/gate_history/` | earlier gate versions, each measured on train before use |
| `data_generation/` | Kaggle notebook/script that ran Qwen3-4B (llama.cpp, greedy, prompts p1/p2) to rewrite abstained questions; used only to measure the prompts offline. `llm_todo.jsonl` = model inputs |
| `logs/` | evaluation logs (`train_eval.log`, `s131_eval.txt`, `s144_p1*.txt`, `s143_train.txt`, `s151_ci_train_43709738149.txt`) and `rewrite_out.jsonl` (raw model outputs from the Kaggle run) |
| `data_manifest.json` | every file under `/code/training_code`, `/code/models`, `/code/config` with size and SHA-256; dataset counts; base-model URL, revision and checksum (generated at image build by `make_manifest.py`) |

The source scripts in `src/` were run on the development laptop (Windows, Python 3.14) with Windows paths for
the train split; inside the image use `train.sh` and `src/score_train.py`.

## How the gate was obtained

1. `python3 pipeline/evaluate_train.py --train <train_dir>` → precision of every rule kind on train.
2. Kinds with precision ≥ 0.50 and ≥ 5 answered train questions are allowed (`src/tune_gate.py` checks this
   with leave-one-business-out). Later versions (`configs/gate_history/gate_v*.json`) added or removed single
   kinds after re-measuring them on train; the final file is `configs/gate_final.json`.
3. The model prompt `p1` was selected on train: p1 21 correct / 3 wrong, p2 12 correct / 7 wrong
   (`logs/s131_eval.txt`); p1 + `cross_guard` 21 correct / 0 wrong (`logs/s144_p1b.txt`).

Note: `evaluate_train.py` overwrites `config/gate.json`; run it on a copy of `/code` if you only want to check.

## Verification run

```
bash /code/training_code/train.sh                 # rules + Qwen3-4B, writes /tmp/train_check/{submission,questions}.jsonl, score.txt
DATAMATE_LLM=0 bash /code/training_code/train.sh  # rules only
```

Reference result of the same image code on train (GitHub Actions, CPU only, run 43709738149):
2,584 correct / 35 wrong / 381 abstain, PA +0.8497 (`logs/s151_ci_train_43709738149.txt`).
This is an in-sample number (the rules were developed on train), not an estimate for unseen businesses.

Hardware used: Windows laptop (CPU) for the rules; Kaggle GPU for the offline model measurement; GitHub Actions
ubuntu-24.04 runners (2 vCPU, no GPU) for the Docker runs. Decoding is greedy (temperature 0, top_k 1, seed 0,
one request at a time), but llama.cpp results can differ between hardware: two CPU-only Docker runs on the public
questions (GitHub runs 43703717661 and 43712548810) differed in 1 of 1,000 answers.
