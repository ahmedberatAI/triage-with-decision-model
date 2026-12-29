cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1; P=~/proje/ortam/venv/bin/python
$P devam_29aralik/butce_1dk.py --cikti butce1_duyarlik 2>&1 | grep -v "^\[labels" | tail -14
$P devam_29aralik/butce_1dk.py --hedef ucsd caviar --cikti butce1_temiz 2>&1 | grep -v "^\[labels" | tail -14
