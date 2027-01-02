# T0'in tur basina karsiligi: hazir sinirin kac kati (oran) ve fiziksel deger
import json, os, numpy as np

# -*- coding: utf-8 -*-
"""M: T0 (bilinen turler) VEYA karar modeli (yalniz kurali olmayan turler, 0,60). Etiket okur.  python m_duzeni.py [iitb]"""
import json, os, sys
IITB = False
if IITB: sys.path[:0] = [os.path.expanduser("~/proje_iitb/kod"), os.path.expanduser("~/proje_iitb/deney"), "$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama"]
import numpy as np
import nadirlik as ND, temiz_test as TT, rules as R
from kural_bilen_pc_kos import r0, kol_oku, C
DEV = ("shanghaitech", "avenue"); tur, fps = ND.tur, ND.fps; BU = "$HOME/triage-with-decision-model/deney_kural_bilen"
N = {d: r0(d + "_normal") for d in DEV}; TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
var = lambda t: t in TB and R.default_params([t])["cats"][t].get("enabled", False)
def t0(k, cikar=()): return {v: np.max([-np.log(TB[t](s[:, j])) if var(t) and t not in cikar else np.zeros(len(s)) for j, t in enumerate(tur(k))], 0) >= 3.007 for v, s in r0(k).items()}
def mdl(k, dosya="S30", kuralsiz=None):
    M = kol_oku(k, "x=" + dosya, {v: len(s) for v, s in r0(k).items()}, fps(k))[1]; ks = [j for j, t in enumerate(tur(k)) if not var(t)] if kuralsiz is None else kuralsiz
    return {v: np.isin(m.argmax(1), ks) & (m.max(1) >= .60) for v, m in M.items()}
TEK = ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")
g = np.linspace(0, 1, 200001); o = {}
for t in TB:
    if not var(t): continue
    i = np.flatnonzero(-np.log(TB[t](g)) >= 3.007); s = float(g[i[0]]) if len(i) else None; r = None if s is None else (s / .49 if s < .5 else 1 + (s - .5) / .5); o[t] = {"puan": s, "oran": r, "sure_gerekir": bool(s is not None and s >= .49), "hazir": R.RULE_DEFS[t]["th"], "n": R.RULE_DEFS[t]["n"]}
    print(t, "puan", s, "oran", r, R.RULE_DEFS[t]["th"])
json.dump(o, open(BU + "/sinirlar.json", "w"), indent=1)
