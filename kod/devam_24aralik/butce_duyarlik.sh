# bash butce_duyarlik.sh [--hedef ucsd caviar --cikti butce_temiz] [--etiketsiz]
cd ~/proje/kod; PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 nice -n 10 ~/proje/ortam/venv/bin/python devam_24aralik/butce_duyarlik.py "$@" 2>&1 | grep -v "^\[labels\]"
