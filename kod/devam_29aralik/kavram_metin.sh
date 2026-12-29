#!/bin/bash
# bash devam_29aralik/kavram_metin.sh [--sahte]
cd ~/proje/kod; export OZET_SURUM=0 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
~/proje/ortam/venv/bin/python devam_29aralik/kavram_metin.py "$@" 2>&1
