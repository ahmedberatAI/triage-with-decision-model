export PROJE_ROOT=~/proje_iitb PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1; cd ~/proje_iitb/kod; D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama
[ "$1" = bicim ] && { printf '\n- %s: bütün kararlar hazır, etiketler açılmadan özetleri:\n' "$(date +%H.%M)"; cd ~/proje_iitb/sonuclar; sha256sum pc/iitb_{T0,T1,S30e,Ce,R0A}.npz etiketsiz/iitb_R0.npz pc/iitb_normal_{T1,R0A}.npz; cd - >/dev/null; } >> $D/KAYIT.md
~/proje/ortam/venv/bin/python $D/puan.py $1
