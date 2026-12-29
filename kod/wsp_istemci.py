# -*- coding: utf-8 -*-
"""WSP oturumuna komut gonderir ve yaniti yazdirir.  python3 wsp_istemci.py OTURUM '{"komut": "bilgi"}'  (ya da - : stdin)"""
import glob
import json
import os
import sys
import time

kok = os.path.expanduser(sys.argv[1])
k = json.loads(sys.stdin.read() if sys.argv[2] == "-" else sys.argv[2])
n = len(glob.glob(os.path.join(kok, "komut", "*.json"))) + 1
y = os.path.join(kok, "komut", "%04d.json" % n)
json.dump(k, open(y + ".part", "w", encoding="utf-8"), ensure_ascii=False)
os.replace(y + ".part", y)
c = os.path.join(kok, "yanit", "%04d.json" % n)
for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 1200):
    if os.path.exists(c):
        print(open(c, encoding="utf-8").read())
        break
    time.sleep(0.5)
else:
    print(json.dumps({"bekliyor": "%04d" % n}))
