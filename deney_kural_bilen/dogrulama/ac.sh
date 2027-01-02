V=~/proje/veri/iitb; P=~/proje/ortam/venv/bin/python; D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama
$P -I $D/ac.py $V/zip/$1.zip $V/$2 $V/kapali_$2 tb7bdEZE $3
for f in $(ls $V/$2/*.avi); do ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames -of csv=p=0 $f; done > $V/$2.probe
awk -F, '{k=$1" "$2"x"$3" "$4; n[k]++; s[k]+=$5} END{for(k in n) print k, n[k]" video", s[k]" kare"}' $V/$2.probe
