# -*- coding: utf-8 -*-
"""3_mimari 3.3 ve 3.4: modelin okudugu metin. Etiket okunmaz, model yuklenmez.
  python bulgu.py yaz [KUME...]   -> girdi/<kume>.jsonl ({vid, f, T, acik, K, metin}), girdi/<kume>_istem.json ({onek, soru, turler})
  python bulgu.py cevir           -> girdi/cevir.jsonl (6.1: 60 olaysiz pencere x K1-K4)
  python bulgu.py goster KUME [N]
metin </state> satirini icermez: model girdisi = onek + metin + "\\n</state>\\n\\n" + soru."""
import json
import os
import random
import sys

import ortak as O
import numpy as np
import kanit as KN
import serit as S

KILAVUZ = """How to read the observation:
A detector and a tracker watched the last 1.5 seconds; no image is given. Software has already compared every measurement with its limit, so do not compare numbers yourself. Decide what the findings mean together and whether they fit a situation in the contract.
- "unusual" means rarely seen when nothing happens; "very unusual" means almost never seen when nothing happens.
- "clear view" findings are reliable. Findings marked "may be false" come from a body that was hidden or cut, so its shape, height and speed can jump although nothing happened.
- Things: "clearly seen", "probably" and "doubtful" say how sure the detector is.
- One finding can have several causes: a person riding something moves fast without running, and people walking side by side are close without fighting.
- Everything that is not listed was checked and is ordinary."""
BOY = 1.7
GORUNUS = ["clear view", "partly hidden by others, so this may be false", "cut by the picture edge, so this may be false"]
GORUNUSLU = ("running", "falling", "fighting", "jumping", "dancing")
OLGULU = [r for r in KN.KURAL if r not in ("bicycle", "car", "motorcycle", "skateboarding")]  # nesne kurallari "Things in view" satirindadir
TASIT = ("bicycle", "car", "motorcycle", "skateboard", "truck", "bus")
COGU = "- Nothing stands out."


def onek(s):
    satir = ["- %s: %s." % (k.replace("_", " "), v) for k, v in s["alerts"].items()]
    izin = s.get("allowed")
    return (O.K.BAS + "Site: " + s["scene"] + "\n\nSite contract. Raise an alert only in these situations:\n" + "\n".join(satir) +
            ("\nExplicitly allowed at this site: " + izin + "." if izin else "") + "\n\n" + KILAVUZ + "\n\nObservation now:\n")


def sayi(v, n=1):
    return "%g" % round(float(v), n)


def kisi_satiri(n):
    return "People in view: %d (%s)." % (n, "nobody" if n <= 0 else "one person" if n == 1 else "a few" if n <= 3 else "several" if n <= 9 else "a crowd")


def nesne(n):
    p = ["clearly seen" if n["g"] >= 0.6 else "probably" if n["g"] >= 0.4 else "doubtful",
         "all the time" if n["s"] >= 80 else "part of the time" if n["s"] >= 30 else "briefly"]
    if n["v"] is not None:
        p.append("moving" if n["v"] >= 0.5 else "standing still")
    if n["k"]:
        p.append("with a person")
    elif n["v"] is not None:  # izi olculemeyen nesnenin yaninda kisi olup olmadigi bilinmez
        p.append("nobody with it")
    return "%s (%s)" % (n["t"].replace("_", " "), ", ".join(p))


def olgu(ad, x, ek):
    if ad == "running":
        return "The fastest person moves at %s m/s, %s" % (sayi(x * KN.TH[ad]["spd"] * BOY), "running speed" if x >= 1 - S.EPS else "faster than walking")
    if ad == "loitering":
        return "One person has stayed around the same spot for %s s" % sayi(x * KN.TH[ad]["dwell"], 0)
    if ad == "falling":
        return "A body is as low as a lying person" if ek == 1 else "A body became %s%% lower within two seconds" % sayi(min(100 * x * KN.TH[ad]["drop"], 99), 0)
    if ad == "fighting":
        return "Two people very close together move quickly against each other, %s m/s" % sayi(ek * BOY)
    if ad == "throwing":
        return "A small thing flies quickly through the picture"
    if ad == "jumping":
        return "A body moves up and down by %s m" % sayi(x * KN.TH[ad]["osc"] * BOY)
    if ad == "dancing":
        return "A body changes its shape quickly"
    return "The largest person fills %s%% of the picture height" % sayi(min(100 * x * KN.TH[ad]["hfrac"], 100), 0)


def suren(x, f0, f, A, fps):
    """Pencerenin icinde en son x >= A olan kareye kadar, en cok 0,5 s boslukla suren kesintisiz sure (s), en cok 60"""
    i = np.nonzero(x[max(f - int(61 * fps), 0):f + 1] >= A - S.EPS)[0]
    b = np.nonzero(np.diff(i) > 0.5 * fps + 1)[0]
    return min(max((i[-1] - i[b[-1] + 1 if len(b) else 0] + 1) / fps, 0.1), 60.0)


def bulgular(x, e, f, n, sn, fps):
    """x, e: kanit dizileri; pencere [f - n + 1, f]. Yalniz <= f kareleri kullanilir."""
    f0, L = max(f - n + 1, 0), []
    for r in OLGULU:
        j, A, T = KN.NO[r], sn["A"][r], sn["T"][r]
        w = x[f0:f + 1, j, 0]
        q = int(np.argmax(w))
        if w[q] < A - S.EPS:
            continue
        g, ek = e[f0 + q, j]
        p = [olgu(r, float(w[q]), float(ek)), "very unusual" if w[q] >= T - S.EPS else "unusual", "for %.1f s" % suren(x[:, j, 0], f0, f, A, fps)]
        if r in GORUNUSLU:
            p.append(GORUNUS[int(g)])
        L.append((w[q] / T, "- " + "; ".join(p) + "."))
    return [s for _, s in sorted(L, key=lambda q: -q[0])[:4]]


def metin(o, B):
    N = [nesne(n) for n in o.get("nesne", [])[:4]]
    return "\n".join([kisi_satiri(o["kisi"]), "Things in view: %s." % ("; ".join(N) if N else "none"), "Findings:"] + (B or [COGU]))


def pencere(o, x, e, f, n, tur, sn, fps):
    """-> (acik, K, metin)"""
    K = S.adaylar(x, f, n, tur, sn["A"])
    return S.acik_mi(K, tur, o.get("nesne", [])), K, metin(o, bulgular(x, e, f, n, sn, fps))


def yaz(kumeler):
    sn = S.sinir()
    os.makedirs(O.GIRDI, exist_ok=True)
    for k in kumeler:
        s, tur, V, fps, n = O.K.sozlesme_yukle(O.ds(k)), O.turler(k), KN.oku(k), O.fps(k), S.adim(k)
        W = {(w["vid"], w["f"]): w for w in O.satirlar(os.path.join(O.PC, k + "_ozet2_1.5.jsonl"))}
        G = [d for d in O.satirlar(os.path.join(O.PC, k + "_S30.jsonl")) if "vid" in d]
        L = []
        for d in G:
            w = W[(d["vid"], d["f"])]
            assert w["T"] == d["T"]
            a, K, m = pencere(w["o"], *V[d["vid"]], d["f"], n, tur, sn, fps)
            L.append({"vid": d["vid"], "f": d["f"], "T": d["T"], "acik": a, "K": K, "metin": m})
        with open(os.path.join(O.GIRDI, k + ".jsonl"), "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(d) + "\n" for d in L)
        with open(os.path.join(O.GIRDI, k + "_istem.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"onek": onek(s), "soru": O.K.secim_metni(tur), "turler": tur}, f, indent=1)
        print("%-20s pencere %5d acik %5d (%%%.0f) kural adayli %%%.0f" % (k, len(L), sum(d["acik"] for d in L), 100 * np.mean([d["acik"] for d in L]), 100 * np.mean([bool(d["K"]) for d in L])), flush=True)


def cevir():
    """6.1: hicbir bulgusu, tasiti olmayan, en az bir kisili 60 olaysiz ShanghaiTech penceresi; yalniz metin degisir"""
    k = "shanghaitech_normal"
    W = {(w["vid"], w["f"]): w["o"] for w in O.satirlar(os.path.join(O.PC, k + "_ozet2_1.5.jsonl"))}
    H = [d for d in O.satirlar(os.path.join(O.GIRDI, k + ".jsonl")) if d["metin"].endswith(COGU) and W[(d["vid"], d["f"])]["kisi"] > 0
         and not any(n["t"] in TASIT for n in W[(d["vid"], d["f"])]["nesne"])]
    K1 = "- The fastest person moves at 4.1 m/s, running speed; very unusual; for 2.0 s; %s."
    BIS = {"t": "bicycle", "g": 0.9, "s": 100, "v": 4.1, "k": True}
    L = []
    for d in random.Random(0).sample(H, 60):
        o = W[(d["vid"], d["f"])]
        for kip, m, K in (("K1", metin(o, [K1 % GORUNUS[0]]), ["running"]), ("K2", metin(o, [K1 % GORUNUS[2]]), ["running"]),
                          ("K3", metin(dict(o, nesne=[BIS] + o["nesne"]), [K1 % GORUNUS[0]]), ["bicycle", "running"]), ("K4", metin(o, []), [])):
            L.append({"vid": d["vid"], "f": d["f"], "T": d["T"], "acik": True, "K": K, "metin": m, "kip": kip})
    with open(os.path.join(O.GIRDI, "cevir.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(d) + "\n" for d in L)
    print("cevir", len(L), "havuz", len(H))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "yaz":
        yaz(a[1:] or O.KUMELER)
    elif a[0] == "cevir":
        cevir()
    else:  # acik pencerelerden sabit tohumla
        L = [d for d in O.satirlar(os.path.join(O.GIRDI, a[1] + ".jsonl")) if d["acik"]]
        for d in random.Random(0).sample(L, int(a[2]) if len(a) > 2 else 3):
            print("--- %s %d acik %s K %s\n%s" % (d["vid"], d["f"], d["acik"], d["K"], d["metin"]))
