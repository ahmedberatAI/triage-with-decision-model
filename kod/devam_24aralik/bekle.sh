# bash bekle.sh DOSYA EN_COK_SANIYE : dosya olusana kadar bekler, sonra egitim durumunu yazar
n=0; while [ ! -s "$HOME/proje/$1" ] && [ $n -lt $2 ]; do sleep 5; n=$((n + 5)); done
date +%T; ls -la --time-style=+%T ~/proje/egitim/yaygin | tail -n +4 | awk '{print $6,$7}'; ls -la --time-style=+%T ~/proje/sonuclar/pc/*_OK.npz | awk '{print $6,$7}'; tail -1 ~/proje/egitim/isi_bekci.log
nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,power.draw --format=csv,noheader
