"""CI helper (15/11/2026): tach de public_test thanh N phan theo doanh nghiep de chay song song tren GitHub Actions.

  python3 make_shard.py plan  <split> <shards> <max_q>              -> in JSON list chi so shard co cau hoi
  python3 make_shard.py make  <split> <out> <shards> <idx> <max_q>  -> tao thu muc de con (questions.jsonl + data/<biz> + file le)
  python3 make_shard.py merge <split> <dir_chua_cac_submission> <out> <max_q> -> gop, sap dung thu tu de goc

max_q = 0 -> lay het; >0 -> chi lay max_q cau dau (chay thu nhanh).
Chia biz theo so cau (tham lam, biz nhieu cau xep truoc) de cac shard gan bang nhau.
"""
import json, pathlib, shutil, sys


def load(split, max_q):
    rows = [json.loads(l) for l in (pathlib.Path(split) / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows[:max_q] if max_q > 0 else rows


def assign(rows, shards):
    cnt = {}
    for r in rows:
        cnt[r["business_id"]] = cnt.get(r["business_id"], 0) + 1
    load_, own = [0] * shards, {}
    for biz in sorted(cnt, key=lambda b: (-cnt[b], b)):
        i = min(range(shards), key=lambda k: (load_[k], k))
        own[biz] = i
        load_[i] += cnt[biz]
    return own, load_


def main():
    cmd = sys.argv[1]
    if cmd == "plan":
        split, shards, max_q = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        own, load_ = assign(load(split, max_q), shards)
        print(json.dumps([i for i in range(shards) if load_[i] > 0]))
    elif cmd == "make":
        split, out, shards, idx, max_q = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
        rows = load(split, max_q)
        own, _ = assign(rows, shards)
        mine = [r for r in rows if own[r["business_id"]] == idx]
        (out / "data").mkdir(parents=True, exist_ok=True)
        for f in split.iterdir():
            if f.is_file() and f.name != "questions.jsonl":
                shutil.copy2(f, out / f.name)
        for biz in sorted({r["business_id"] for r in mine}):
            src = split / "data" / biz
            if src.exists():
                shutil.copytree(src, out / "data" / biz)
        (out / "questions.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in mine), encoding="utf-8")
        print(f"shard {idx}/{shards}: {len(mine)} cau, biz = {sorted({r['business_id'] for r in mine})}")
    elif cmd == "merge":
        split, src, out, max_q = sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4]), int(sys.argv[5])
        rows = load(split, max_q)
        got = {}
        for f in sorted(src.rglob("submission.jsonl")):
            for l in f.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    p = json.loads(l)
                    got[p["id"]] = p
        miss = [r["id"] for r in rows if r["id"] not in got]
        out.write_text("".join(json.dumps(got.get(r["id"], {"id": r["id"], "type": "abstain"}), ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        ans = sum(1 for r in rows if got.get(r["id"], {}).get("type", "abstain") != "abstain")
        print(f"MERGED {len(rows)} dong -> {out} | tra loi {ans} | thieu {len(miss)}")
        if miss:
            print("THIEU:", miss[:20])
            sys.exit(1)
    else:
        sys.exit("lenh khong hop le: " + cmd)


if __name__ == "__main__":
    main()
