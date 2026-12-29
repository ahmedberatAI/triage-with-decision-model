# Temiz testten SONRA, sonuc gorulduktan sonra eklenen (kesif amacli) karsilastirmalar: ayni donmus puanlar, ayni betik; yontem degismez. Raporda "sonradan" diye anilir.
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; P=~/proje/ortam/venv/bin/python
[ -e ~/proje/sonuclar/pc/temiz.json ] || { echo "once temiz test"; exit 1; }
$P temiz_test.py --kume ucsd behave caviar --boot 2000 --cikti temiz_ek --kol R0A=R0A Ce=Ce S30e=S30e SC30e=SC30e Msde=Msde --cift Ce:R0A Ce:HEP Msde:R0A Msde:Ce R0A:HEP S30e:HEP 2>&1 | grep "^- "
$P temiz_test.py --kume ucsd --boot 2000 --cikti temiz_ucsd_ek --kol R0A=R0A Ce=Ce NKe=NKe OKe=OKe --cift Ce:NKe Ce:OKe Ce:R0A NKe:R0A OKe:R0A 2>&1 | grep "^- "
$P temiz_test.py --kume shanghaitech avenue --boot 2000 --cikti gelistirme_ek --kol R0A=R0A Ce=Ce NKe=NKe OKe=OKe --cift Ce:R0A Ce:NKe Ce:OKe 2>&1 | grep "^- "
