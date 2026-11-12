"""02/11/2026: tao tools\\s80_docker_sim_v11.py tu s28_docker_sim_v8.py (khong sua s28).
Khac: thu muc D:\\_dockersim_zalo_v11<tag>, ref mac dinh logs\\v11_train.jsonl, bo MOI bien DATAMATE_* khoi env."""
import pathlib
T = pathlib.Path(__file__).resolve().parent
s = (T / 's28_docker_sim_v8.py').read_text(encoding='utf-8')
rep = [
    ("cho code v8 (ban sao s15_docker_sim.py", "cho code v11 (ban sao s28_docker_sim_v8.py 02/11/2026; ban goc s15_docker_sim.py"),
    ("tools\\\\s28_docker_sim_v8.py --picks", "tools\\\\s80_docker_sim_v11.py --picks"),
    ("'logs' / 'v8_train.jsonl'", "'logs' / 'v11_train.jsonl'"),
    ("r'D:\\_dockersim_zalo_v8' + a.tag", "r'D:\\_dockersim_zalo_v11' + a.tag"),
    ("for k in ('DATAMATE_V8', 'DATAMATE_HEALTH', 'DATAMATE_EXTRA', 'DATAMATE_PC'):",
     "for k in [k for k in env if k.upper().startswith('DATAMATE_')]:"),
]
for o, n in rep:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
(T / 's80_docker_sim_v11.py').write_text(s, encoding='utf-8', newline='\n')
print('OK', len(s))
