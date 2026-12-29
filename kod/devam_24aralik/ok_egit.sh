# Kare tahmini kolu: 5 egitim, isi icin adim basina bekleme; her kume arasinda mola. Biten egitim ve puan dosyasi atlanir. Isi bekcisi bu betikle baslar ve biter.
cd ~/proje/kod; export YAYGIN_KUME="shanghaitech avenue ucsd" OK_NEFES=${OK_NEFES:-0.025} PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
bash isi_bekci2.sh 70 > /dev/null 2>&1 & B=$!; trap "kill $B 2>/dev/null" EXIT
for d in ucsd avenue shanghaitech; do
  ~/proje/ortam/venv/bin/python yaygin_rakipler.py oto_hepsi ~/proje/veri/yaygin_kok $d 2>&1 | grep -v "^\[labels\]"
  [ -s ~/proje/sonuclar/pc/${d}_normal_OK.npz ] || { echo "HATA $d"; exit 1; }
  echo "$(date +%T) $d bitti $(nvidia-smi --query-gpu=temperature.gpu,power.draw --format=csv,noheader)"; sleep 20
done
ls -la --time-style=+%T ~/proje/sonuclar/pc/*_OK.npz | awk '{print $6,$7,$5}'; echo OK EGITIM TAMAM
