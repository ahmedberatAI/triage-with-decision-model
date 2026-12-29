# DONDURMA, bir kez: ozet listesi yazilir, kayit defterine zaman damgali girdi eklenir. Kuru deneme: bash dondur_yaz.sh kuru  (hicbir sey yazmaz)
cd ~/proje/kod; P=~/proje/ortam/venv/bin/python; S=~/proje/sonuclar/pc
[ -e kurallar/dondurma_ozetleri.txt ] && { echo "liste var: dondurma bir kez yapilir"; exit 1; }
[ -e $S/temiz.json ] && { echo "temiz.json var"; exit 1; }
for d in ucsd behave caviar; do ls ~/proje/veri/$d/dogruluk/* 2>/dev/null | head -1 | grep -q . && { echo "etiket dosyasi acilmis: $d"; exit 1; }
  for k in R0A Ce S0+e KDe S30e SC30e SC0e SC4e Msde; do [ -s $S/${d}_$k.npz ] || { echo "eksik kol: ${d}_$k"; exit 1; }; done; done
for k in NKe He OKe; do [ -s $S/ucsd_$k.npz ] || { echo "eksik kol: ucsd_$k"; [ "$1" = kuru ] || exit 1; }; done
if [ "$1" = kuru ]; then c="$($P -c 'import dondur as d; print(len(d.dosyalar()), "dosya; listenin ozeti KURU")')"; else c="$($P dondur.py yaz)" || exit 1; fi
echo "$c"
$P - "$1" "$c" <<'E'
import sys, time
kuru, c = sys.argv[1] == "kuru", sys.argv[2]
t = open("devam_24aralik/dondurma_metni.md", encoding="utf-8").read()
for a, b in (("@SAAT@", time.strftime("%H.%M")), ("@SAYI@", c.split()[0]), ("@OZET@", c.split()[-1]), ("@OK@", ", OKe"), ("@OKNOT@", "")):
    assert t.count(a) == 1, (a, t.count(a))
    t = t.replace(a, b)
assert "@" not in t.replace("0,5@", ""), "doldurulmamis yer"
if kuru:
    print(t[:400])
else:
    y = "ON_KAYIT.md"
    s = open(y, encoding="utf-8").read()
    open(y, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n\n" + t.strip("\n") + "\n")
    print("DONDURMA TAMAM", time.strftime("%H:%M:%S"))
E
