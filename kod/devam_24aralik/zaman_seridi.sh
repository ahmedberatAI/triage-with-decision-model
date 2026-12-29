cd ~/proje/kod; PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 nice -n 10 ~/proje/ortam/venv/bin/python devam_24aralik/zaman_seridi.py 2>&1 | grep -v "^\[labels\]"
