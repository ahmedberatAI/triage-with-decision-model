cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
~/proje/ortam/venv/bin/python devam_24aralik/okuyucu_duyarlik.py --kume ucsd behave caviar --boot 2000 --cikti temiz_donmus_okuyucu --kol R0A=R0A Ce=Ce S30e=S30e SC30e=SC30e Msde=Msde \
 --cift SC30e:R0A SC30e:C SC30e:Ce SC30e:S30e Ce:R0A Msde:R0A SC30e:Msde 2>&1
