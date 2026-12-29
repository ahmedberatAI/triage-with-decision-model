cd ~/proje/kod; ~/proje/ortam/venv/bin/python demo_video.py ~/proje/veri/yaygin_kok "/tmp/demo_$1_$2.png" $1 $2 2>&1 | grep -v "^\[labels\]"
