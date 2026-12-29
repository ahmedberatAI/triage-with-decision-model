# Etiketler: yalnizca dondurmadan SONRA alinir. Resmi kaynaklar; adres, boyut ve SHA-256 kaydi dogruluk_kaydi.txt'ye yazilir.
D=~/proje/veri; L=~/proje/kod/kurallar/dondurma_ozetleri.txt; K=$D/dogruluk_kaydi.txt; H=0
[ -s "$L" ] || { echo "dondurma listesi yok: etiketler acilmaz"; exit 1; }
B=https://homepages.inf.ed.ac.uk/rbf
al() { mkdir -p "$(dirname "$2")"; [ -s "$2" ] || { curl -sfL --retry 4 --retry-delay 5 -m 300 -o "$2.part" "$1" && mv "$2.part" "$2"; } || { echo "ALINAMADI $1"; H=1; return; }; echo "$(date +%F\ %T) $1 $(stat -c %s "$2") $(sha256sum "$2" | cut -c1-64)" >> $K; }
echo "== $(date +%F\ %T) dondurma listesi $(sha256sum "$L" | cut -c1-64)" >> $K
# UCSD: arsiv 24 Aralik'ta videolarla birlikte indirilmisti; yalnizca iki .m dosyasi cikarilir
mkdir -p $D/ucsd/dogruluk; tar -xzf $D/ucsd/UCSD_Anomaly_Dataset.tar.gz -C $D/ucsd/dogruluk --wildcards '*UCSDped1.m' '*UCSDped2.m' || H=1
find $D/ucsd/dogruluk -name "UCSDped*.m" ! -name "._*" -exec sha256sum {} \; >> $K
# groups.inf.ed.ac.uk ayni dosyaya 403 veriyor; veri kumesi sahibinin ozdes resmi sayfasi (homepages, ayni 11.208 baytlik sayfa) aciyor
al $B/BEHAVEDATA/INTERACTIONS/markup.txt $D/behave/dogruluk/markup.txt
for x in Walk1/wk1gt Walk2/wk2gt Walk3/wk3gt Browse1/br1gt Browse2/br2gt Browse3/br3gt Browse4/br4gt Browse_WhileWaiting1/bww1gt Browse_WhileWaiting2/bww2gt \
 Rest_InChair/ricgt Rest_SlumpOnFloor/rsfgt Rest_WiggleOnFloor/rwgt Rest_FallOnFloor/rffgt LeftBag/lb1gt LeftBag_AtChair/lb2gt LeftBag_BehindChair/lbbcgt LeftBox/lbgt LeftBag_PickedUp/lbpugt \
 Meet_WalkTogether1/mwt1gt Meet_WalkTogether2/mwt2gt Meet_WalkSplit/mws1gt Meet_Split_3rdGuy/ms3ggt Meet_Crowd/mc1gt Fight_RunAway1/fra1gt Fight_RunAway2/fra2gt \
 Fight_OneManDown/fomdgt1 Fight_OneManDown/fomdgt2 Fight_OneManDown/fomdgt3 Fight_Chase/fcgt; do al $B/CAVIARDATA1/$x.xml $D/caviar/dogruluk/$x.xml; done
echo "klip: $(ls $D/caviar/mp4 | wc -l), etiketi olan: $(for v in $(ls $D/caviar/mp4); do ls $D/caviar/dogruluk/${v%.mp4}/*.xml > /dev/null 2>&1 && echo 1; done | wc -l)"
du -ch $D/ucsd/dogruluk $D/behave/dogruluk $D/caviar/dogruluk | tail -4; [ $H = 0 ] && echo "ETIKETLER TAMAM" || echo "EKSIK VAR"
