# -*- coding: utf-8 -*-
"""Kart kosularinin ozeti. Etiket okur (F1 icin).  python ozet.py AD=KUME[:SOZLESME_TUR] ..."""
import glob, json, os, sys
BU = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(BU, "..")]
import numpy as np, kural_bilen_pc_kos as KB, temiz_test as TT
from kural_bilen_pc_kos import C
pc = lambda x: [round(float(np.percentile(x, q)), 1) for q in (50, 95, 99, 100)] if len(x) else None
out = json.load(open(BU + "/ozet.json")) if os.path.exists(BU + "/ozet.json") else {}
for a in sys.argv[1:]:
    ad, ds = a.split("="); d = os.path.join(BU, "sonuc", "t1_" + ad); K, M, DG, kare, B, hata, kd = [], [], [], 0, [], [], 0; U = {}
    for p in sorted(glob.glob(d + "/*.jsonl")):
        L = [json.loads(l) for l in open(p, encoding="utf-8")]; v = os.path.basename(p)[:-6]; f = [x["f"] for x in L]; kd += f[-1] + 1 - f[0] - len(f); kare += len(L); K += [x["pl_ms"] + x["dec"]["lat_ms"] for x in L[25:]]; U[v] = np.array([x["dec"]["score"] >= .5 for x in L])
        q = json.load(open(p.replace(".jsonl", ".karar.json"), encoding="utf-8")); M += [x["kareden_karara_ms"] for x in q["karar"]]; DG += q["degisim"]; hata += [q["hata"]] if q["hata"] else []
    I = [l.split() for l in open(d + "/izleme.txt")]; I = np.array([[float(x) for x in l[:6]] for l in I if len(l) == 8]); c = np.diff(I[:, 4:], axis=0); u = np.r_[False, (c.sum(1) > 0) & (c >= 0).all(1)] & (I[:, 1] > 10); y = np.zeros(len(I)); y[1:] = 100 * c[:, 0] / np.maximum(c.sum(1), 1)
    o = {"video": len(U), "dk": kare / 60 / (24 if ds == "shanghaitech" else 25), "kural_ms": pc(K), "model_ms": pc(M), "karar": len(M), "2s_asan": int(sum(x > 2000 for x in M)), "gpu": float(np.median(I[u, 1]) / 10), "gpu_ort": float(np.mean(I[u, 1]) / 10), "cpu": float(np.median(y[u])), "bellek_gib": float((I[:5, 2].mean() - I[:, 2].min()) / 1048576), "isi": float(I[:, 3].max() / 1000), "kayip_kare": int(kd), "hata": hata}
    if DG: o["cumle"] = {"n": len(DG), "hazir_ms": pc([x["hazir_ms"] for x in DG]), "ilk_karar_ms": pc([x["ilk_karar_ms"] for x in DG if "ilk_karar_ms" in x]), "n_ilk": sum("ilk_karar_ms" in x for x in DG)}
    if ds in ("shanghaitech", "avenue"):
        r = KB.r0(ds); E = TT.etiket(ds, {v: len(r[v]) for v in U}); k = lambda x, n: np.r_[x, np.zeros(max(n - len(x), 0), bool)][:n]; s = np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], k(U[v], len(r[v])), KB.C.get_dataset_cfg(ds)["fps"], E[v].get("belirsiz")) for v in U]).sum(0); z = TT.olc(s); o.update(f1=float(z[0]), yakalanan=int(s[1]), olay=int(s[0]), yanlis=float(z[3]))
    out[ad] = o; print(ad, json.dumps(o))
json.dump(out, open(BU + "/ozet.json", "w"), indent=1)
