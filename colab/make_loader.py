"""Sinh 1 dòng Python (colab/loader_line.txt) để dán vào 1 ô Colab:
giải nén bundle từ Drive + ghi qwen_sql_vote.py + định nghĩa V(cmd) (chạy shell, mở log trong tab file của Colab)."""
import base64, pathlib, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
blob = base64.b64encode(zlib.compress((ROOT / "pipeline" / "qwen_sql_vote.py").read_bytes(), 9)).decode()
code = f'''
import os, glob, zlib, base64, subprocess, traceback, io, contextlib
from google.colab import files as _files
def V(cmd, path='/content/status.txt'):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    open(path, 'w').write(r.stdout[-30000:] + '\\nSTDERR:\\n' + r.stderr[-6000:] + '\\nRC=' + str(r.returncode))
    _files.view(path)
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    try:
        zips = glob.glob('/content/drive/MyDrive/zalo/*.zip')
        print('ZIPS', zips)
        z = [p for p in zips if 'zalo_colab_bundle' in p]
        if not os.path.isdir('/content/ws/cache/public_test'):
            r = subprocess.run('rm -rf /content/ws && mkdir -p /content/ws && cp "%s" /content/b.zip && cd /content/ws && unzip -q -o /content/b.zip' % z[0], shell=True, capture_output=True, text=True)
            print('UNZIP', r.returncode, r.stdout[-800:], r.stderr[-800:])
        open('/content/ws/pipeline/qwen_sql_vote.py', 'wb').write(zlib.decompress(base64.b64decode('{blob}')))
        print('OK', sorted(os.listdir('/content/ws')), len(os.listdir('/content/ws/cache/train')), len(os.listdir('/content/ws/cache/public_test')))
    except BaseException:
        print(traceback.format_exc())
open('/content/status.txt', 'w').write(_buf.getvalue())
_files.view('/content/status.txt')
'''
outer = base64.b64encode(zlib.compress(code.encode(), 9)).decode()
line = f"import zlib,base64;exec(zlib.decompress(base64.b64decode('{outer}')).decode())"
(ROOT / "colab" / "loader_line.txt").write_text(line, encoding="utf-8")
print(len(line))
