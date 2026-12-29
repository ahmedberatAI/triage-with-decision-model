#!/bin/bash
# Buyuk dosyayi karta parca parca kopyalar; baglanti koparsa kaldigi yerden surer, sonunda SHA-256 karsilastirir. bash karta_kopya.sh YEREL UZAK(jetson ev dizinine gore)
Y=$1; U=$2; N=$(stat -c %s "$Y"); O=$(sha256sum "$Y" | cut -c1-64)
for d in $(seq 40); do
  n=$(timeout 25 ssh -o BatchMode=yes -o ConnectTimeout=8 jetson "stat -c %s $U 2>/dev/null || echo 0" 2>/dev/null | tr -dc 0-9); [ -z "$n" ] && { sleep 5; continue; }
  [ "$n" -gt "$N" ] && { timeout 25 ssh -o BatchMode=yes jetson "truncate -s 0 $U" 2>/dev/null; continue; }
  [ "$n" = "$N" ] && break
  tail -c +$((n + 1)) "$Y" | ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 jetson "cat >> $U" 2>/dev/null
done
u=$(timeout 60 ssh -o BatchMode=yes jetson "sha256sum $U" 2>/dev/null | cut -c1-64); [ "$u" = "$O" ] && echo "kopya tamam: $U $N bayt, ozet ayni" || { echo "HATA: ozet farkli $U ($u)"; exit 1; }
