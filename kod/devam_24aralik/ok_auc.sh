cd ~/proje/kod; n=0; while [ ! -s ~/proje/sonuclar/pc/$1_OK.npz ] && [ $n -lt 80 ]; do sleep 4; n=$((n + 4)); done; date +%T
OMP_NUM_THREADS=2 nice -n 10 ~/proje/ortam/venv/bin/python devam_24aralik/ok_auc.py "$@" 2>&1 | grep -v "^\[labels\]"
