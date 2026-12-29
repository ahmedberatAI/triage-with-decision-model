# -*- coding: utf-8 -*-
"""Sonuc belgesini sablondan uretir: {{komut}} satirlari, komutun ciktisiyla degistirilir (sayilar elle yazilmaz).
python3 belge_uret.py sablon.md cikti.md      (sablonda: {{sonuc_tablosu.py ana $E/x.json --kol S0 KD}})"""
import os
import re
import subprocess
import sys

KOD = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(os.environ.get("PROJE_ROOT", os.path.expanduser("~/proje")), "sonuclar", "etiketsiz").replace("\\", "/")  # PROJE_ROOT: PC'deki kopya


def calistir(m):
    k = m.group(1).replace("$E", E).split()
    r = subprocess.run([sys.executable, os.path.join(KOD, k[0])] + k[1:], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, cwd=KOD)
    if r.returncode:
        raise SystemExit("HATA: %s\n%s" % (m.group(1), r.stderr[-600:]))
    return r.stdout.strip()


s = open(sys.argv[1], encoding="utf-8").read()
s = re.sub(r"\{\{(.+?)\}\}", calistir, s)
open(sys.argv[2], "w", encoding="utf-8").write(s)
print("yazildi:", sys.argv[2], len(s), "karakter")
