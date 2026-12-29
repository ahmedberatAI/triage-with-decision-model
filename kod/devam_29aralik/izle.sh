#!/bin/bash
# saniyede bir: saat, GPU yuku (binde), bos bellek (kB), en yuksek sicaklik (mC), islemci (dolu, bos), guc raylari toplami ve GPU rayi (mW; okunamiyorsa -1)
H=$(ls -d /sys/bus/i2c/drivers/ina3221/1-004*/hwmon/hwmon* 2>/dev/null)
while sleep 1; do
  T=-1; G=-1; if cat $(echo $H | cut -d" " -f1)/curr1_input > /dev/null 2>&1; then T=0; for h in $H; do for c in 1 2 3; do
    a=$(cat $h/curr${c}_input 2>/dev/null || echo 0); v=$(cat $h/in${c}_input 2>/dev/null || echo 0); p=$((a * v / 1000)); T=$((T + p)); grep -qi gpu $h/in${c}_label 2>/dev/null && G=$p; done; done; fi
  echo "$(date +%s.%N) $(cat /sys/devices/gpu.0/load) $(awk '/MemAvailable/{print $2}' /proc/meminfo) $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1) $(awk '/^cpu /{print $2+$3+$4+$6+$7+$8, $5}' /proc/stat) $T $G"
done
