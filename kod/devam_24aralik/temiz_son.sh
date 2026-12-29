# Temiz test: BIR KEZ. Once dondurma denetimi, sonra uc kume, sonra UCSD tek basina (NK, H, varsa OK).
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; P=~/proje/ortam/venv/bin/python; S=~/proje/sonuclar/pc
[ -e $S/temiz.json ] && { echo "temiz.json var: test bir kez calistirilir"; exit 1; }
$P dondur.py denetle || exit 1
K="R0A=R0A Ce=Ce S0+e=S0+e KDe=KDe S30e=S30e SC30e=SC30e SC0e=SC0e SC4e=SC4e Ms=Ms Msde=Msde"
$P temiz_test.py --kume ucsd behave caviar --boot 2000 --cikti temiz --kol $K \
 --cift SC30e:R0A SC30e:R0 SC30e:C SC30e:Ce SC30e:R SC30e:Rortak SC30e:M SC30e:D SC30e:Ms SC30e:Msde SC30e:S30e SC30e:SC0e SC30e:SC4e SC30e:KDe SC30e:HEP S30e:R0A S30e:Ce > /tmp/temiz.txt 2>&1 || { tail -5 /tmp/temiz.txt; exit 1; }
OK=""; OKC=""; [ -s $S/ucsd_OKe.npz ] && { OK="OKe=OKe"; OKC="SC30e:OKe"; }
$P temiz_test.py --kume ucsd --boot 2000 --cikti temiz_ucsd --kol $K NKe=NKe He=He $OK --cift SC30e:R0A SC30e:NKe SC30e:He $OKC SC30e:Ce SC30e:HEP > /tmp/temiz_ucsd.txt 2>&1 || { tail -5 /tmp/temiz_ucsd.txt; exit 1; }
echo TEMIZ TEST TAMAM
