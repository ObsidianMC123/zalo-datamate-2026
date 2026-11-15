"""Score a submission.jsonl against the train answers (PA = (correct - wrong) / N).
    python3 /code/training_code/src/score_train.py <submission.jsonl> [answers.jsonl]
Uses the same scorer as development (pipeline/common.py::score).
"""
import collections, json, pathlib, sys

sys.path.insert(0, "/code/pipeline")
sys.path.insert(0, "/code/datamate")
from common import score  # noqa: E402

sub_path = pathlib.Path(sys.argv[1])
ans_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "/code/training_code/data/train/answers.jsonl")
rd = lambda p: [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
gold = {r["id"]: r for r in rd(ans_path)}
sub = {r["id"]: r for r in rd(sub_path)}
tot = collections.Counter()
for i, g in gold.items():
    tot[score(sub.get(i, {"id": i, "type": "abstain"}), g)] += 1
n = len(gold)
print(f"N={n} correct={tot['correct']} wrong={tot['wrong']} abstain={tot['abstain']} PA={(tot['correct'] - tot['wrong']) / n:+.4f}")
