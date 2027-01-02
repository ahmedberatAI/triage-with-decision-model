# -*- coding: utf-8 -*-
"""Adim 1: dokumlerden kural puanlari (yalniz projenin yukleyicisi, ozellikleri ve rules.py). Video basina onbellek."""
import glob, os, sys, multiprocessing as mp
K = os.path.expanduser("~/proje_iitb/kod"); sys.path.insert(0, K); os.environ["PROJE_ROOT"] = os.path.expanduser("~/proje_iitb")
import numpy as np, common as C, features as F, rules as R
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onbellek"); S = os.path.expanduser("~/proje_iitb/sonuclar/dumps/")
def bir(a):
    k, p = a; ds = k.replace("_normal", ""); cf = C.DATASETS[ds]; o = "%s/%s__%s.npy" % (OUT, k, os.path.basename(p)[:-6])
    if os.path.exists(o): return
    fr = F.load_jsonl(p); n = max(int(d["f"]) for d in fr) + 1; X = F.compute_features(F.frames_dense(fr, n, cf["fps"]), fps=cf["fps"])
    s = R.rule_scores(X, F.FEATURE_NAMES, R.default_params(cf["cats"]), cf["cats"], np.array(["v"] * n)); np.save(o + ".t.npy", s); os.replace(o + ".t.npy", o)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    L = [(k, p) for k in ("shanghaitech_normal", "avenue_normal", "iitb", "iitb_normal") for p in sorted(glob.glob(S + k + "/*.jsonl"))]
    with mp.Pool(12) as q: q.map(bir, L, chunksize=1)
    print(len(L), len(glob.glob(OUT + "/*.npy")))
