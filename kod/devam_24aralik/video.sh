# gosterim videosu -> proje klasoru
cd ~/proje/kod; mkdir -p ~/proje/gecici; nice -n 10 env OMP_NUM_THREADS=2 PYTHONWARNINGS=ignore ~/proje/ortam/venv/bin/python demo_video.py ~/proje/veri/yaygin_kok ~/proje/gecici/gosterim.mp4 2>&1 | grep -v "^\[labels\]"
cp ~/proje/gecici/gosterim.mp4 $HOME/triage-with-decision-model/rapor/Canli_Gosterim_Xavier.mp4 && ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration -of default=nw=1 ~/proje/gecici/gosterim.mp4
