#!/bin/bash
D=~/proje/veri/ucsd; mkdir -p $D; cd $D
curl -sL --retry 5 -C - -A "Mozilla/5.0" -o UCSD_Anomaly_Dataset.tar.gz http://www.svcl.ucsd.edu/projects/anomaly/UCSD_Anomaly_Dataset.tar.gz
stat -c %s UCSD_Anomaly_Dataset.tar.gz; md5sum UCSD_Anomaly_Dataset.tar.gz
# yalnizca adlar: dogruluk dosyalari cikarilmiyor
tar tzf UCSD_Anomaly_Dataset.tar.gz > icerik.txt; wc -l < icerik.txt; sed -E 's#/[^/]+$##' icerik.txt | sort | uniq -c | awk '{print $1, $2, $3}' | head -130 | awk 'NR<=6||/gt|Test/' | head -60; grep -vE '\.(tif|bmp)$|/$' icerik.txt | head -20
