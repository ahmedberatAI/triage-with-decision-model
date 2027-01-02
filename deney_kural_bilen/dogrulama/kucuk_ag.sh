export PROJE_ROOT=~/proje_iitb OZET_SURUM=0 PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
ls -la ~/proje/egitim/ayarli2 ~/proje/egitim/ayarli2/ms | head -40
cd ~/proje_iitb/kod; D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama
for i in 1 2 3; do nice -n 5 ~/proje/ortam/venv/bin/python $D/kucuk_ag.py egit && break; done && ~/proje/ortam/venv/bin/python $D/kucuk_ag.py puan
