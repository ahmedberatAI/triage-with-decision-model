# -*- coding: utf-8 -*-
"""Kendi kendini sinama: python test.py. Model ve etiket kullanmaz; U1 ve U3 yolu, yeni logitler yerine kayitli S30 ile calistirilir."""
import json
import os
import random
import re

import ortak as O
import numpy as np
import bulgu as B
import kanit as KN
import ozet2 as Z
import serit as S

sn, r = S.sinir(), random.Random(0)
tamam = lambda ad, k, ek="": (print("%s %s %s" % ("GECTI " if k else "KALDI ", ad, ek), flush=True), KALAN.append(ad) if not k else None)  # noqa: E731
KALAN = []


def pencereler(k, fr):
    """kesilmis kayittan bastan hesap: kanit, ozet2, metin"""
    fps, tur, n = O.fps(k), O.turler(k), S.adim(k)
    x, e = KN.hesapla(fr, fps)
    P = {f: (o,) + B.pencere(o, x, e, f, n, tur, sn, fps) for f, _, o, _ in Z.video_ozetleri(fr, fps, O.PENCERE_S)}
    return x, e, P


# 1. sozlesme, izgara, metin bicimi
D = {k: O.satirlar(os.path.join(O.GIRDI, k + ".jsonl")) for k in O.KUMELER}
ok = {a: True for a in ("tur sirasi sozlesmeyle ayni", "onek sonu ve soru metni", "izgara S30 ile ayni", "acik <= K, K <= sozlesme", "metinde </state> ve kural bayragi yok", "bos pencere kapali")}
for k in O.KUMELER:
    i = json.load(open(os.path.join(O.GIRDI, k + "_istem.json"), encoding="utf-8"))
    s30 = O.satirlar(os.path.join(O.PC, k + "_S30.jsonl"))
    s = O.K.sozlesme_yukle(O.ds(k))
    ok["tur sirasi sozlesmeyle ayni"] &= i["turler"] == list(s["alerts"]) == s30[0]["turler"]
    ok["onek sonu ve soru metni"] &= i["soru"] == O.K.secim_metni(list(s["alerts"])) and i["onek"][-20:] == O.K.onek_metni(s)[-20:] and i["onek"].endswith("\n\nObservation now:\n") \
        and i["onek"].split("How to read")[0] == O.K.onek_metni(s).split("How to read")[0]
    ok["izgara S30 ile ayni"] &= [(d["vid"], d["f"], d["T"]) for d in D[k]] == [(d["vid"], d["f"], d["T"]) for d in s30[1:]]
    ok["acik <= K, K <= sozlesme"] &= all(set(d["K"]) <= set(i["turler"]) and (d["acik"] or not d["K"]) for d in D[k])
    ok["metinde </state> ve kural bayragi yok"] &= all("state>" not in d["metin"] and "MET" not in d["metin"] and not d["metin"].endswith("\n") for d in D[k])
    ok["bos pencere kapali"] &= all(not d["acik"] for d in D[k] if d["metin"] == "People in view: 0 (nobody).\nThings in view: none.\nFindings:\n" + B.COGU)
SATIR = re.compile(r"- .+?; (very )?unusual; for \d+\.\d s(; (%s))?\." % "|".join(map(re.escape, B.GORUNUS)))
ok["her metin satiri 3.4 biciminde"] = all(len(q) >= 4 and q[0].startswith("People in view: ") and q[1].startswith("Things in view: ") and q[2] == "Findings:" and len(q) <= 7
                                         and (q[3:] == [B.COGU] or all(SATIR.fullmatch(t) for t in q[3:])) for k in O.KUMELER for d in D[k] for q in [d["metin"].split("\n")])
for a, b in ok.items():
    tamam(a, b)

# 2. nedensellik: video kesilince onceki kanit, metin ve puan degismez; kayitli ozet2 ile yeniden hesap ayni
E = {q: json.load(open(os.path.join(O.BU, "esik_%s.json" % q))) for q in ("U0", "U2")}
say, kotu, oz = 0, [], True
for k in O.KUMELER:
    V, KV = KN.oku(k), {q: S.Kume(k, q) for q in ("U0", "U2")}
    dk = S.kararlar(k, "U2")
    W = {(w["vid"], w["f"]): w["o"] for w in O.satirlar(os.path.join(O.PC, k + "_ozet2_1.5.jsonl"))}
    G = {(d["vid"], d["f"]): d for d in D[k]}
    g = int(round(O.GECIKME_S * O.fps(k)))
    for v in r.sample(sorted(u for u in V if len(V[u][0]) > 4 * O.fps(k)), 3):
        fr = KN.yukle_dokum(k, v)
        n = min(r.randint(int(3 * O.fps(k)), len(fr) - 1), 4000)
        x, e, P = pencereler(k, fr[:n])
        esit = np.array_equal(x, V[v][0][:n]) and np.array_equal(e, V[v][1][:n])
        for f, (o, a, K, m) in P.items():
            if (v, f) in G and (f + 1) % S.adim(k) == 0:
                d = G[(v, f)]
                esit &= (a, K, m) == (d["acik"], d["K"], d["metin"])
                oz &= json.loads(json.dumps(o)) == W[(v, f)]
                say += 1
        for q in KV:
            H = E[q]
            tam = KV[q].puan(H["T"], H["theta_H"], H["theta_Y"])[v]
            kes = S.puanla(x[:, :, 1].astype(float), S.yay([c for c in dk[v] if c[0] < n] if q == "U2" else [], n, g), KV[q].j, len(KV[q].tur), H["T"], H["theta_H"], H["theta_Y"])
            esit &= np.array_equal(kes, tam[:n])
        if not esit:
            kotu.append((k, v, n))
tamam("nedensellik (27 video, %d pencere)" % say, not kotu, kotu or "")
tamam("yeniden hesaplanan ozet2 kayitliyla ayni", oz)

# 3. kayitli puanlar: butce, bicim, serit guvencesi, kapali pencerede sessizlik
for q in E:
    dk_, ok1, ok2, ok3 = [], True, True, True
    for k in O.KUMELER:
        z, U = np.load(os.path.join(O.KARAR, "%s_%s.npz" % (k, q))), S.Kume(k, q)
        T = {d["vid"]: d["T"] for d in D[k]}
        ok1 &= set(z.files) == set(T) and all(z[v].shape == (T[v], len(U.tur)) and z[v].dtype == np.float32 and np.isfinite(z[v]).all() for v in z.files)
        p = np.concatenate([z[v].max(1) for v in U.X]) >= 0.5
        gm, h, y = U.g_maske(E[q]["T"]), U.lam(0) >= E[q]["theta_H"], U.lam(2) >= E[q]["theta_Y"]
        ok2 &= np.array_equal(p, gm | h | y)
        ok3 &= not (p & ~gm & np.isneginf(U.lam(2))).any()
        if k in O.OLAYSIZ:
            dk_.append(60 * p.mean())
    tamam("%s butce" % q, np.mean(dk_) <= 10 and np.allclose(dk_, E[q]["dk_saat"], atol=0.01), "%.2f / %.2f, ortalama %.2f dk/saat" % (*dk_, np.mean(dk_)))
    tamam("%s bicim" % q, ok1)
    tamam("%s uyari <=> G | H | Y" % q, ok2)
    tamam("%s kapali pencerede yalniz G" % q, ok3)
bos = S.puanla(np.zeros((50, len(KN.HEPSI))), S.yay([], 50, 5), [(0, "running", KN.NO["running"])], 1, sn["T"], 0.0, 0.0)
tamam("bos video puani 0", not bos.any())

# 4. U1 / U3 / H kapali yolu, S30 logitleriyle
yol = S.lojit_yolu
S.lojit_yolu = lambda k, kol: yol(k, "U2")
k = "avenue"
a, b, c = S.kararlar(k, "U1"), S.kararlar(k, "U2"), S.kararlar(k, "U3")
tamam("U1 yolu, S30 ile U2'yi verir", a == b)
tamam("U3: izgara ayni, kararlar yarim kaymis", all([q[0] for q in a[v]] == [q[0] for q in c[v]] and [q[1:] for q in c[v]] == [q[1:] for q in a[v][len(a[v]) // 2:] + a[v][:len(a[v]) // 2]] for v in a))
for kol, h in (("U1", True), ("U3", False)):
    e = S.esik_bul(kol, h)
    tamam("%s esik%s" % (kol, ", H kapali" if h else ""), np.mean(e["dk_saat"]) <= 10 and (not h or all(m[1] == 0 for m in e["dk_saat_G_H_Y"])), e["dk_saat"])
S.lojit_yolu = yol

# 5. cevirme girdisi
L = O.satirlar(os.path.join(O.GIRDI, "cevir.jsonl"))
g = {}
for d in L:
    g.setdefault((d["vid"], d["f"]), {})[d["kip"]] = d["metin"]
fark = lambda p, q: [i for i, (x, y) in enumerate(zip(p.split("\n"), q.split("\n"))) if x != y]  # noqa: E731
tamam("cevir: 60 x 4, kipler yalniz beklenen satirda ayrilir", len(L) == 240 and len(g) == 60 and all(
    set(m) == {"K1", "K2", "K3", "K4"} and fark(m["K1"], m["K2"]) == [3] and fark(m["K1"], m["K3"]) == [1] and fark(m["K1"], m["K4"]) == [3] for m in g.values()))
print("\nSONUC:", "HEPSI GECTI" if not KALAN else "KALAN: %s" % KALAN)
raise SystemExit(bool(KALAN))
