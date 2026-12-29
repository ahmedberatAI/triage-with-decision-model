# bash video2.sh                -> rapor/Canli_Gosterim_Xavier.mp4      bash video2.sh KLASOR SAHNE T -> tek kare
cd ~/proje/kod; export OZET_SURUM=0 OMP_NUM_THREADS=2 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1; P=~/proje/ortam/venv/bin/python; G=~/proje/gecici/gosterim/gosterim01.mp4
if [ -n "$3" ]; then $P devam_29aralik/demo_video2.py ~/proje/veri/yaygin_kok $G "$1/video_$2_$3.png" $2 $3 2>&1 | grep -v "^\[labels"; exit; fi
nice -n 5 $P devam_29aralik/demo_video2.py ~/proje/veri/yaygin_kok $G ~/proje/gecici/gosterim2.mp4 2>&1 | grep -v "^\[labels"
cp ~/proje/gecici/gosterim2.mp4 $HOME/triage-with-decision-model/rapor/Canli_Gosterim_Xavier.mp4 && ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration -of default=nw=1 ~/proje/gecici/gosterim2.mp4
