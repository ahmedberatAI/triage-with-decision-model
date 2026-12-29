cd ~/proje/veri/ucsd; nice -n 19 tar tzf UCSD_Anomaly_Dataset.tar.gz > icerik.txt; wc -l < icerik.txt
grep -v '/\._' icerik.txt | sed -E 's#/[^/]+$##' | sort | uniq -c | awk '{print $1, $2}' > klasor.txt; wc -l < klasor.txt; head -4 klasor.txt; grep -E 'Ped[s]?[12]' klasor.txt | sed -E 's#(Train|Test)[0-9]+#\1NN#' | awk '{k[$2]++; n[$2]+=$1} END {for (x in k) print x, "klasor", k[x], "dosya", n[x]}' | sort
grep -v '/\._' icerik.txt | grep -vE '\.(tif|bmp)$|/$' | head -20
tail -2 ~/proje/egitim/zincir.log
