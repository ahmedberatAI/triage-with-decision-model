# -*- coding: utf-8 -*-
"""Derleme yolu icin istemler: ayni kavram cumlesinden kurali bulut modeli bir kez yazar (geri bildirim yok).
  python devam_29aralik/yazar_istemi.py shanghaitech_tekerlek|ucsd_tekerlek|kavramlar"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import c_yazar_istemi as CY  # noqa: E402
import karar as K  # noqa: E402
import ozet as O  # noqa: E402
from devam_29aralik import kavram as KV  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
if sys.argv[1] == "kavramlar":
    print("""A fixed camera watches a pedestrian walkway. A YOLO object detector reports objects with the 80 COCO class names below. The site manager adds the entries
below to the list of alerts. For every entry, list the COCO classes whose detection should raise that alert. Work from this text only; do not use any tools and do not
read any files; reply directly. You get one attempt.

ENTRIES
%s

COCO CLASSES
%s

Reply with only one JSON object: {"<entry name>": ["<class>", ...], ...}""" % ("\n".join("- %s: %s." % k[1] for k in KV.KAVRAM), ", ".join(O.COCO80)))
else:
    s = K.sozlesme_yukle(sys.argv[1])
    K.sozlesme_yukle = lambda ad: s  # ayni istem uretici, yeni sozlesme
    print(CY.istem(sys.argv[1].split("_")[0]))
