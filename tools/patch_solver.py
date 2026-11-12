# Ap cac sua adapter 01/11/2026 len ban backup sach cua solver.py (tranh loi edit_file voi ky tu $).
import pathlib, shutil
ROOT = pathlib.Path(r'D:\workspacezalo')
src = ROOT / 'backup_20261101_adapter' / 'datamate' / 'solver.py'
dst = ROOT / 'datamate' / 'solver.py'
t = src.read_text(encoding='utf-8')

def rep(old, new):
    global t
    assert t.count(old) == 1, ('khong khop 1 lan', old[:60], t.count(old))
    t = t.replace(old, new)

rep("""    raw=norm(v)
    mixed=""", """    raw=norm(v)
    # So luong ghi kem don vi: '2 thùng', '1 xe 4m3', '1 cuộn 10m', '-1 kg' -> chi lay so dung dau.
    lead=re.match(r'\\s*(-?\\d+(?:[.,]\\d+)?)\\s*(\\D.*)$',str(v))
    if lead:
        rest=norm(lead[2])
        tok=rest.split()[0] if rest else ''
        if re.fullmatch(r'[a-z]+',tok) and tok not in ('d','vnd','dong','k','tr','trieu','nghin','ngan','ty','ti') \\
                and not re.search(r'[.,]\\d{3}$',lead[1]):
            try:return float(lead[1].replace(',','.'))
            except ValueError:pass
    mixed=""")

rep("""def read_csv(path):""", '''def partial_date(raw,row=None):
    """Ngay ghi tay thieu nam ('1/4', '1 thg 4'): lay nam tu o ngay-gio khac cung dong
    (vd cot 'Gio' la datetime day du) hoac tu ten sheet ('Thang 04-2025')."""
    s=str(raw or '').strip()
    if not s:return None
    m=re.fullmatch(r'(\\d{1,2})\\s*[/\\-.]\\s*(\\d{1,2})',s) or re.fullmatch(r'(\\d{1,2})\\s*(?:thg|thang|th)\\s*(\\d{1,2})',norm(s))
    if not m:return None
    dd,mm=int(m[1]),int(m[2])
    years=[]
    if row:
        for k,v in row.items():
            if isinstance(v,(dt.datetime,dt.date)) and v.month==mm:years.append(v.year)
        y=re.search(r'(20\\d{2})',str(row.get('_source_sheet','')))
        if y:years.append(int(y[1]))
    for yy in years:
        try:return dt.date(yy,mm,dd)
        except ValueError:pass
    return None
def read_csv(path):''')

rep("""        d=date(field(row,*cols['day']))
        if not oid or d is None:return None""", """        rawday=field(row,*cols['day'])
        d=date(rawday)
        if d is None:d=partial_date(rawday,row)
        if not oid or d is None:return None""")

rep("""        self.orders[oid]={'id':oid,'date':d,'status':st,'customer':str(cust or ''),""",
    """        if empty_customer(cust):cust=''   # 'kl', 'le', 'Khach le'... = khach vang lai, khong phai khach
        self.orders[oid]={'id':oid,'date':d,'status':st,'customer':str(cust or '').strip(),""")

dst.write_text(t, encoding='utf-8', newline='\n')
print('patched', dst, len(t.splitlines()), 'lines')
