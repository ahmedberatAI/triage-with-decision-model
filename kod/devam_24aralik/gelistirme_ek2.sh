# Sonradan eklenen karsilastirma: kucuk ag ile ayarlanan kurallar, gelistirme kumeleri (sekil icin; ayni donmus puanlar)
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
~/proje/ortam/venv/bin/python temiz_test.py --kume shanghaitech avenue --boot 2000 --cikti gelistirme_ek --kol R0A=R0A Ce=Ce NKe=NKe OKe=OKe S30e=S30e SC30e=SC30e Msde=Msde --cift Ce:R0A Ce:NKe Ce:OKe Msde:R0A Msde:Ce S30e:R0A SC30e:R0A 2>&1 | grep "^- "
