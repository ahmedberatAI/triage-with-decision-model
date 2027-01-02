# KUME...: once kurallar, ozetler, model kararlari, birlesim
R=~/proje_iitb; export PROJE_ROOT=$R OZET_SURUM=0 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; P=~/proje/ortam/venv/bin/python; D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama
cd $R/kod; $P $D/kollar.py kural || exit 1
for h in "$@"; do
  [ -s $R/sonuclar/etiketsiz/${h}_ozet.jsonl ] || $P s0_kos.py ozet --dataset iitb --dumps $R/sonuclar/dumps/$h --out $R/sonuclar/etiketsiz/${h}_ozet.jsonl --adim 1.5 --jobs 12 | tail -1
  [ -s $R/sonuclar/pc/${h}_ozet2_1.5.jsonl ] || $P s1_kos.py ozet --kume $h --adim-s 1.5 --jobs 12 | tail -1; done
bash isi_bekci.sh 70 & B=$!; trap "kill $B 2>/dev/null" EXIT
for h in "$@"; do for i in 1 2 3; do [ -s $R/sonuclar/pc/${h}_S30.jsonl ] && break; OMP_NUM_THREADS=2 $P s1_kos.py kos --kume $h --kol S30 --duzen eski 2>&1 | tail -1; done; done
$P $D/kollar.py birlestir
