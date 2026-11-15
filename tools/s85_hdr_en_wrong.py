"""12/11/2026: liet ke cau doi trang thai giua s83 none va hdr_en (v12) + cau hoi + gold."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
a = json.loads((ROOT / 'logs' / 's83_perturb_none.json').read_text(encoding='utf-8'))
b = json.loads((ROOT / 'logs' / (sys.argv[1] if len(sys.argv) > 1 else 's83_perturb_hdr_en.json')).read_text(encoding='utf-8'))
qs = {q['id']: q for q in map(json.loads, open(TRAIN / 'questions.jsonl', encoding='utf-8'))}
gold = {g['id']: g for g in map(json.loads, open(TRAIN / 'answers.jsonl', encoding='utf-8'))}
for i, s in b['status'].items():
    if s == 'wrong' and a['status'][i] != 'wrong':
        print(i, b['biz'][i], a['status'][i], '->', s, '|', qs[i]['question'], '| as_of', qs[i].get('as_of_date'))
        print('   none:', a['pred'][i], '| en:', b['pred'][i], '| gold:', json.dumps(gold[i], ensure_ascii=False)[:200])
