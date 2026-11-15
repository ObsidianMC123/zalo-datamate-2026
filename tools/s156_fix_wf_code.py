"""15/11/2026 v24: sua docker-llm.yml (job export) kiem /code la thu muc that (BTC bao /code/predict.sh not found voi image v23).
  py -X utf8 tools\\s156_fix_wf_code.py
"""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
p = ROOT / ".github" / "workflows" / "docker-llm.yml"
src = (ROOT / "docker" / "docker-llm.yml.bak_v23").read_bytes().decode("utf-8")
old = '          docker run --rm --network none --entrypoint "" "$IMG" find /code/ -maxdepth 2 -not -path "*/datamate/*" -not -path "*/pipeline/*"\n'
assert src.count(old) == 1, src.count(old)
new = r'''          # v24: dung DUNG lenh BTC `find /code -maxdepth 2` (KHONG co dau / cuoi -> khong theo symlink).
          # Image v23 co /code la symlink -> /app nen BTC bao "/code/predict.sh not found in the image".
          docker run --rm --network none --entrypoint "" "$IMG" find /code -maxdepth 2 -not -path "*/datamate/*" -not -path "*/pipeline/*"
          docker run --rm --network none --entrypoint "" "$IMG" sh -c 'test -d /code && test ! -L /code && test -f /code/predict.sh && test ! -L /code/predict.sh && find /code -maxdepth 2 | grep -qx /code/predict.sh' \
            || { echo "LOI: /code phai la thu muc that chua predict.sh (khong symlink)"; exit 1; }
          # kiem tinh (khong chay container): file code/predict.sh phai nam that trong filesystem cua image
          cid=$(docker create "$IMG")
          docker export "$cid" | tar -tvf - > /tmp/fs_list.txt
          docker rm "$cid" >/dev/null
          grep -E ' code/(predict\.sh|README\.md)$' /tmp/fs_list.txt
          grep -E ' code/predict\.sh$' /tmp/fs_list.txt | grep -q '^-' || { echo "LOI: code/predict.sh khong phai file that trong image"; exit 1; }
          docker image inspect -f 'Cmd={{json .Config.Cmd}} WorkingDir={{.Config.WorkingDir}} Entrypoint={{json .Config.Entrypoint}}' "$IMG"
'''
out = src.replace(old, new)
p.write_bytes(out.encode("utf-8"))
print("ok", len(src), "->", len(out))
