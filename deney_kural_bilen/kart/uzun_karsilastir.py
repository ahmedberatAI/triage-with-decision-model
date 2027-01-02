# canli uzun kosu ile ayni videolarin cevrimdisi M sonucu: olaysiz kayitta uyarida gecen sure
import os, sys, json
BU = os.path.dirname(os.path.abspath(__file__)); sys.argv = ["x"]; src = open(os.path.join(BU, "..", "m_duzeni.py"), encoding="utf-8").read(); b = src.index("if IITB:\n    sys.argv")
IITB = True; G = {"__name__": "x", "__file__": os.path.join(BU, "..", "m_duzeni.py")}; sys.argv = ["x", "iitb"]; exec(compile(src[:b], "m", "exec"), G)
import numpy as np
n0, nm = G["t0"]("iitb_normal"), G["mdl"]("iitb_normal"); ad = sorted(n0)[:70]; off = np.concatenate([n0[v] | nm[v] for v in ad]); o0 = np.concatenate([n0[v] for v in ad])
L = [json.loads(l)["dec"] for l in open(os.path.join(BU, "sonuc", "t1_uzun", "uzun60.jsonl"), encoding="utf-8")]; c = np.array([x["score"] >= .5 for x in L]); m = min(len(off), len(c))
print("IITB", G["IITB"], "video", ad[0], ad[-1], "kare", len(off), len(c)); print("uyari dk/saat: cevrimdisi kural", 60*o0.mean(), "cevrimdisi M", 60*off.mean(), "canli", 60*c.mean(), "kare uyumu", (off[:m] == c[:m]).mean())
