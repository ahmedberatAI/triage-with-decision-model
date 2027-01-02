export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama/denetci
for i in 1 2 3; do ~/proje/ortam/venv/bin/python $D/d2.py > $D/cikti.txt 2>$D/hata.txt && break; echo deneme $i; tail -4 $D/hata.txt; done; cat $D/cikti.txt
