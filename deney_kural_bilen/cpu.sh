cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES=
~/proje/ortam/venv/bin/python $HOME/triage-with-decision-model/deney_kural_bilen/"$@"
