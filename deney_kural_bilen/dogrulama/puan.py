# -*- coding: utf-8 -*-
"""IITB-Corridor: BIR KEZ puanlama. Etiketler yalniz burada okunur.  python puan.py bicim | puan
bicim: etiket dosyalarinin yalniz boyutu, turu ve kare sayisi uyumu (icerik ozeti yok)."""
import glob, json, os, sys
sys.path[:0] = [os.path.expanduser("~/proje_iitb/kod"), os.path.expanduser("~/proje_iitb/deney")]
import numpy as np
import common as C, temiz_test as TT
K = os.path.expanduser("~/proje/veri/iitb/kapali_test"); BU = os.path.dirname(os.path.abspath(__file__)); ES, PC = (os.path.join(C.SONUC, x) for x in ("etiketsiz", "pc")); FPS = 25.0
KOL = ["R0", "R0A", "S30e", "T0", "T1", "Ce"]; CIFT = [("T1", "R0A"), ("T1", "R0"), ("T1", "T0"), ("T1", "S30e"), ("T1", "Ce"), ("T0", "R0A"), ("Ce", "R0A")]
npz = lambda k, h: (lambda z: {v: z[v].max(1) for v in z.files})(np.load(os.path.join(ES if k == "R0" else PC, "%s_%s.npz" % (h, k))))
E = json.load(open(os.path.join(K, "esleme.json"))); kok = lambda p: os.path.splitext(os.path.basename(p))[0].lower()
def esles():
    """video -> etiket dosyasi: ayni govde adi, olmazsa ayni klasor; tek karsilik sart"""
    L = {k: n for k, n in E["etiket"].items()}; o = {}
    for v, n in E["video"].items():
        a = [k for k, m in L.items() if kok(m) == kok(n)] or [k for k, m in L.items() if kok(m).startswith(kok(n)) or kok(n).startswith(kok(m))]
        if len(a) != 1: d = os.path.dirname(n).lower(); a = [k for k, m in L.items() if os.path.dirname(m).lower().startswith(d) or d.startswith(os.path.dirname(m).lower())] if len(a) == 0 else a
        o[v] = a
    return o
if __name__ == "__main__":
    O = esles(); tek = {v: a[0] for v, a in O.items() if len(a) == 1}; print("video", len(O), "tek karsilik", len(tek), "farkli etiket", len(set(tek.values())))
    R0 = npz("R0", "iitb"); A = {v: np.load(os.path.join(K, a + ".npy"), allow_pickle=False) for v, a in tek.items()}
    fark = [len(np.ravel(A[v])) - len(R0[v]) for v in A if v in R0]; print("tur", {(str(x.dtype), x.ndim) for x in A.values()}, "kare farki (etiket - iz): en az %d, en cok %d, sifir olan %d" % (min(fark), max(fark), sum(f == 0 for f in fark)), "| iz olan video", len(R0))
    if sys.argv[1] == "bicim": sys.exit()
    assert not os.path.exists(os.path.join(BU, "sonuc.json")), "puanlama bir kez yapilir"
    Y = {}
    for v, x in A.items():
        x = np.ravel(x); T = len(R0[v]); y = np.zeros(T, bool); n = min(T, len(x)); y[:n] = x[:n] > 0; Y[v] = (y, np.arange(T) >= n)  # etiketi olmayan son kareler puanlanmaz
    V = sorted(Y); S = {k: npz(k, "iitb") for k in KOL}; S["HEP"] = {v: np.ones(len(R0[v])) for v in V}; KL = KOL + ["HEP"]
    B = {k: np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], S[k][v] >= .5, FPS, Y[v][1]) for v in V]) for k in KL}; n = len(B["T1"]); P = np.random.RandomState(0).randint(0, n, (2000, n)); BT = {k: np.array([TT.olc(x) for x in B[k][P].sum(1)]) for k in KL}; out = {"bolum": n, "video": len(V), "kol": {}, "fark": {}}
    from kare_auc import auc, yum
    m = np.concatenate([~Y[v][1] for v in V]); yy = np.concatenate([Y[v][0] for v in V])[m]; print("olayli kare %%%.1f, bolum %d, sure %.1f dk" % (100 * yy.mean(), n, len(m) / FPS / 60)); out["olayli_kare"] = float(yy.mean())
    for k in KL:
        o = TT.olc(B[k].sum(0)); a = 100 * float(auc(yy, np.concatenate([yum(S[k][v].astype(float), .5 * FPS) for v in V])[m])); no = None
        y = os.path.join(ES if k == "R0" else PC, "iitb_normal_%s.npz" % k)
        if k != "HEP" and os.path.exists(y): no = 60 * float(np.mean(np.concatenate(list(npz(k, "iitb_normal").values())) >= .5))
        out["kol"][k] = {"f1": [float(o[0])] + [float(q) for q in np.percentile(BT[k][:, 0], [2.5, 97.5])], "yakalama": float(o[1]), "yakalanan": int(B[k][:, 1].sum()), "olay": int(B[k][:, 0].sum()), "zaman": float(o[2]), "yanlis": float(o[3]), "auc": a, "olaysiz": no}
        print("%-5s F1 %.3f [%.3f; %.3f] yakalanan %d/%d zaman %.3f yanlis %.1f dk/saat AUC %.1f olaysiz egitim %s" % (k, *out["kol"][k]["f1"], out["kol"][k]["yakalanan"], out["kol"][k]["olay"], o[2], o[3], a, None if no is None else "%.1f" % no))
    for a, b in CIFT:
        d = BT[a][:, 0] - BT[b][:, 0]; f = out["kol"][a]["f1"][0] - out["kol"][b]["f1"][0]; out["fark"][a + "-" + b] = [f] + [float(q) for q in np.percentile(d, [2.5, 97.5])]; print("%s - %s: %+.3f [%+.3f; %+.3f]" % (a, b, *out["fark"][a + "-" + b]))
    json.dump(out, open(os.path.join(BU, "sonuc.json"), "w"), indent=1)
