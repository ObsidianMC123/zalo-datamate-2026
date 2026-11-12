import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
for (t, sql) in con.execute("select name, sql from sqlite_master where type='table'"):
    print('##', t, con.execute(f'select count(*) from [{t}]').fetchone()[0])
    print('  ', (sql or '')[:600].replace('\n', ' '))
    for r in con.execute(f'select * from [{t}] limit 2'):
        print('   ', r)
