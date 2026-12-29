#!/bin/bash
# GPU sicaklik bekcisi (PC, WSL): sicaklik HEDEF'i asinca model sureclerini her dongude kisa sureyle durdurur (SIGSTOP/SIGCONT). Hesabi degistirmez.
# Neden: dizustu 24 Aralik 03.47'de egitim sirasinda kendiliginden kapandi; 10.40'ta 143 W ve 87 C goruldu. Kullanim: setsid nohup bash isi_bekci.sh [HEDEF=78] &
HEDEF=${1:-78}; G=~/proje/egitim/isi_bekci.log
exec 9> ~/proje/egitim/isi_bekci.kilit; flock -n 9 || exit 0
D='ortam/venv/bin/python.*(s1_egit|s1_kos|karma|pc_kos|sozlesme_testi2|jevbench|yaygin_rakipler.py oto_|kavram_metin)'
trap 'pkill -CONT -f "$D"; exit' EXIT INT TERM
n=0; top=0
while true; do
  t=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null | cut -d. -f1 | tr -dc 0-9); t=${t:-0}   # surucu "81.90" yazabiliyor
  ara=$(( (t - HEDEF) * 450 )); [ $ara -gt 5000 ] && ara=5000   # her derece icin 0,45 s, en cok 5 s
  if [ $ara -gt 0 ]; then
    P=$(pgrep -f "$D")   # surec listesi once alinir: pgrep yarim saniyeden uzun surebiliyor
    [ -n "$P" ] && { kill -STOP $P; sleep $(printf '%d.%03d' $((ara / 1000)) $((ara % 1000))); kill -CONT $P; top=$((top + ara)); }
  fi
  n=$((n + 1)); [ $((n % 30)) = 0 ] && { echo "$(date +%H:%M:%S) sicaklik $t toplam mola $((top / 1000)) s" >> $G; }
  sleep 3
done
