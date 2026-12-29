# -*- coding: utf-8 -*-
"""CK kolu: kavram cumlesinden bulut modelinin bir kez yazdigi kural (kurallar/ck_<kume>.json) butun videolarda puanlanir. Etiket okunmaz.
  python devam_29aralik/ck_skor.py shanghaitech ucsd  -> sonuclar/pc/<kume>[_normal]_CK.npz"""
import glob
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import features as F  # noqa: E402
import karar as K  # noqa: E402
import kurallar_c as KC  # noqa: E402


def bir(a):
    p, fps, k, turler = a
    fr = F.load_jsonl(p)
    n = max(int(d["f"]) for d in fr) + 1
    fr = F.frames_dense(fr, n, fps)
    return os.path.splitext(os.path.basename(p))[0], KC.skorla(k, turler, F.compute_features(fr, fps=fps), KC.sinif_guvenleri(fr), np.array(["v"] * n), fps)


if __name__ == "__main__":
    for ds in sys.argv[1:]:
        k, turler, fps = C.load_json(os.path.join(C.KOD, "kurallar", "ck_%s.json" % ds)), list(K.sozlesme_yukle(ds + "_tekerlek")["alerts"]), C.get_dataset_cfg(ds)["fps"]
        h = KC.dogrula(k, turler)
        if h:
            raise SystemExit("kural hatali: %s" % h)
        for kume in (ds, ds + "_normal"):
            with mp.Pool(8) as q:
                S = dict(q.map(bir, [(p, fps, k, turler) for p in sorted(glob.glob(os.path.join(C.SONUC, "dumps", kume, "*.jsonl")))], chunksize=1))
            np.savez_compressed(os.path.join(C.SONUC, "pc", "%s_CK.npz" % kume), **S)
            print(kume, "video", len(S), "kare", sum(len(s) for s in S.values()), flush=True)
