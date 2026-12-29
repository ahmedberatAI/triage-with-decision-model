# iki mimari: olay turune gore yakalama ve olaysiz kayitta hangi tur bos yere uyariyor
import os, sys
sys.path.insert(0, os.path.expanduser("~/proje/kod"))
import numpy as np
import common as C, esit_butce as EB, temiz_test as TT
D = TT.D
KOL = {"R0": 0.5, "R0A": 0.5, "C": 0.39, "S0+": 0.59, "SC0": 0.46}
for d in ("shanghaitech", "avenue"):
    cfg = C.get_dataset_cfg(d); fps = cfg["fps"]; cats = cfg["cats"]
    ek = ["R0A=R0A", "SC0=SC0"]
    S, N = (EB.yukle(d, o, [], ek_kol=ek) for o in (d, d + "_normal"))
    E = TT.etiket(d, {v: len(s) for v, s in S["R0"].items()})
    if d == "shanghaitech":
        v0 = sorted(E)[0]; print("anahtarlar", {k: getattr(x, "shape", type(x)) for k, x in E[v0].items()})
    o, s = D.pay(fps)
    say = {}
    for v in sorted(E):
        an = np.asarray(E[v]["anom"]) > 0
        Y = np.asarray(E[v]["Y"] if "Y" in E[v] else E[v]["cats"]) if ("Y" in E[v] or "cats" in E[v]) else None
        for x, e in C.runs(an):
            t = "turu yok"
            if Y is not None:
                YY = Y if Y.shape[0] == len(an) else Y.T
                m = YY[x:e + 1].astype(float).mean(0)
                if m.max() > 0: t = cats[int(m.argmax())]
            a = say.setdefault(t, [0] + [0] * len(KOL)); a[0] += 1
            for i, (k, es) in enumerate(KOL.items()):
                a[i + 1] += bool((S[k][v].max(1) >= es)[max(x - o, 0):e + 1 + s].any())
    print("\n==", d, "olay turune gore yakalanan / toplam:", list(KOL))
    for t, a in sorted(say.items(), key=lambda q: -q[1][0]):
        print("  %-14s %3d | " % (t, a[0]) + "  ".join("%3d" % x for x in a[1:]))
    top = np.sum(list(say.values()), 0); print("  %-14s %3d | " % ("TOPLAM", top[0]) + "  ".join("%3d" % x for x in top[1:]))
    sure = sum(len(x) for x in N["R0"].values()) / fps / 60
    print("  olaysiz kayit %.1f dk; bos uyari dk/saat, ture gore" % sure)
    for k, es in KOL.items():
        P = np.concatenate([N[k][v] for v in sorted(N[k])]); u = P.max(1) >= es; j = P.argmax(1)
        z = {cats[c]: 60 * (u & (j == c)).mean() for c in range(len(cats))}
        print("   %-4s toplam %5.1f | " % (k, 60 * u.mean()) + ", ".join("%s %.1f" % (a, b) for a, b in sorted(z.items(), key=lambda q: -q[1]) if b >= 0.3))
