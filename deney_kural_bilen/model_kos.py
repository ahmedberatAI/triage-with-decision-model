# -*- coding: utf-8 -*-
"""Yeni istemin model kararlari (GPU). Girdi: tasarim/girdi/<kume>.jsonl + <kume>_istem.json. Etiket okunmaz. Dosya adi bekci icin: pc_kos
  python model_kos.py pc_kos KUME... | python model_kos.py pc_kos cevir"""
import json, os, sys, time
import kural_bilen_pc_kos as KB
import pc_kos as PK
G, L = (os.path.join(KB.BU, "tasarim", x) for x in ("girdi", "lojit")); os.makedirs(L, exist_ok=True)
m = None
for k in sys.argv[2:]:
    y = os.path.join(L, k + ".jsonl")
    if os.path.exists(y): print("var", k); continue
    I = json.load(open(os.path.join(G, ("shanghaitech" if k == "cevir" else k) + "_istem.json"), encoding="utf-8"))
    W = [json.loads(l) for l in open(os.path.join(G, k + ".jsonl"), encoding="utf-8")]; A = [i for i, w in enumerate(W) if w.get("acik", True)]
    m = m or PK.ac(None); t = time.time(); lg = PK.logitler(m, I["onek"], [(W[i]["metin"], I["soru"]) for i in A], len(I["turler"]) + 1); R = dict(zip(A, lg))
    with open(y + ".part", "w", encoding="utf-8") as f:
        for i, w in enumerate(W):
            d = {q: w[q] for q in ("vid", "f", "T", "kip") if q in w}; d["lg"] = [round(float(x), 3) for x in R[i]] if i in R else None; f.write(json.dumps(d) + "\n")
    os.replace(y + ".part", y); print(k, "pencere", len(W), "modele giden", len(A), "sure %.0f s" % (time.time() - t), flush=True)
