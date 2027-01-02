cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1
D=$HOME/triage-with-decision-model/deney_kural_bilen; P=~/proje/ortam/venv/bin/python
bash isi_bekci.sh 70 & B=$!; trap "kill $B 2>/dev/null" EXIT
$P $D/"$@"
