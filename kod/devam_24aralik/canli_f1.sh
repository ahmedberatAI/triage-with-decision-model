cd ~/proje/kod; PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 ~/proje/ortam/venv/bin/python canli_f1.py "$@" 2>&1 | grep -v "^\[labels\]"
