cd ~/proje/kod; export OZET_SURUM=0 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1; P=~/proje/ortam/venv/bin/python
for x in "c29_kural_shanghaitech 24" "c29_kural_avenue 25" "c29_gosterim_en 24" "c29_gosterim_tr 24" "c29_od_shanghaitech 24" "c29_degisim 24"; do set -- $x; ls ~/proje/sonuclar/$1/*.jsonl > /dev/null 2>&1 && { echo "== $1"; $P devam_29aralik/c29_ozet.py ~/proje/sonuclar/$1 $2; }; done
$P devam_29aralik/c29_f1.py 2>&1 | grep -v "^\[labels"
