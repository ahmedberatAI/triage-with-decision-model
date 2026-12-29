cd ~/proje/kod; export OZET_SURUM=0 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1 TRANSFORMERS_VERBOSITY=error HF_HUB_DISABLE_PROGRESS_BARS=1
~/proje/ortam/venv/bin/python devam_29aralik/gomme_video.py 2>&1 | grep -vE "^\[labels|Loading weights"
