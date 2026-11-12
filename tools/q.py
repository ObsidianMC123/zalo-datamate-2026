import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
for r in db.execute(sys.argv[2]).fetchall()[:int(sys.argv[3]) if len(sys.argv) > 3 else 40]:
    print(r)
