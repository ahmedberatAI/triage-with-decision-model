cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; P=~/proje/ortam/venv/bin/python
$P temiz_test.py --kume shanghaitech avenue --boot 2000 --cikti gelistirme --kol R0A=R0A Ce=Ce C-Te=C-Te S0+e=S0+e KDe=KDe S30e=S30e SC30e=SC30e SC0e=SC0e SC4e=SC4e NKe=NKe He=He OKe=OKe Ms=Ms Msde=Msde \
 --cift SC30e:R0A SC30e:R0 SC30e:He SC30e:NKe SC30e:OKe SC30e:C SC30e:Ce SC30e:S30e SC30e:SC0e SC30e:SC4e SC30e:R SC30e:M SC30e:Ms SC30e:Msde SC30e:HEP S30e:R0A S30e:Ce > /tmp/gel.txt 2>&1; grep -E "^\| (Kol|D|R|M|Rortak|Ms|SC30e|He|NKe|OKe) |^- " /tmp/gel.txt | cut -c1-330
