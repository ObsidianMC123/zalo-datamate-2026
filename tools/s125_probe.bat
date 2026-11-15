@echo off
cd /d D:\workspacezalo
echo ##### A khach nhom than thiet mua tong
py -X utf8 tools\s116_train_grep14.py "khach .*nhom .*mua tong" 6
echo ##### B nhom X ban duoc bao nhieu ly/dia
py -X utf8 tools\s116_train_grep14.py "nhom .*(bao nhieu|may|bnhiu|tong) (ly|dia|chai|lon|goi|phan|to|cai)" 12
echo ##### C nhom X mat hang nao nhieu nhat
py -X utf8 tools\s116_train_grep14.py "nhom .*(mat hang|mon|san pham) nao .*nhat|nao .*nhat.* nhom" 12
echo ##### D ngay nao ban nhieu tien nhat
py -X utf8 tools\s116_train_grep14.py "ngay (nao|mo) .*nhieu tien nhat|ngay .*doanh thu cao nhat" 8
echo ##### E ban <sp> duoc bao nhieu tien
py -X utf8 tools\s116_train_grep14.py "ban .* duoc bao nhieu tien" 12
echo ##### F khong ban duoc cai nao
py -X utf8 tools\s116_train_grep14.py "khong ban duoc|khong ai mua|e hang|ban e" 8
echo ##### G het hang / chay hang
py -X utf8 tools\s116_train_grep14.py "het hang|chay hang|dut hang" 8
echo ##### H han dung / lo
py -X utf8 tools\s116_train_grep14.py "han dung|het han|hsd|\blo\b" 10
echo [DONE-MARKER]
