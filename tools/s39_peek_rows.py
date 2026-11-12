"""in header + vai dong dau cua tung sheet. py tools\\s39_peek_rows.py <file> [n]"""
import sys, csv
f = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
if f.endswith('.csv'):
    with open(f, encoding='utf-8-sig', errors='replace') as fh:
        for i, row in enumerate(csv.reader(fh)):
            print(row[:25])
            if i >= n: break
else:
    from openpyxl import load_workbook
    wb = load_workbook(f, read_only=True, data_only=True)
    for ws in wb:
        print('## sheet', ws.title, ws.max_row)
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            print([x for x in row][:25])
            if i >= n: break
