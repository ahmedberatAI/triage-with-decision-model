# -*- coding: utf-8 -*-
"""Kurallari bilen karar modeli (KAYIT.md). Etiket okunmaz; puanlama ayri adimdadir.
  python kural_bilen_pc_kos.py denk            -> kuralsiz istem kayitli S30 kararlarini veriyor mu
  python kural_bilen_pc_kos.py goster avenue   -> istemin tamami
  python kural_bilen_pc_kos.py kos KB1|KS1 KUME...
  python kural_bilen_pc_kos.py onay KUME...    -> KO1 (model calismaz)
  python kural_bilen_pc_kos.py esik KOL ; tasi KOL KUME...
  python kural_bilen_pc_kos.py puan CIKTI KUME...
"""
import json, os, sys, time
os.environ["OZET_SURUM"] = "0"
KOD = os.path.expanduser("~/proje/kod"); BU = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, KOD)
import numpy as np
import common as C
import etiketsiz_kos as EK
import karar as K
import ozet2 as Z
import rules as R
import s1_kos as S1
import yanlis_uyari as YU
import esik_etiketsiz as EE
SON = os.path.join(BU, "karar"); os.makedirs(SON, exist_ok=True)
ADIM = 1.5
BOY = 1.7

_eski = YU.kol_oku
def kol_oku(onek, tanim, T, fps, g=1098.0, a=1.5):
    """yeni kollar bu klasorden, otekiler sonuclar/pc'den"""
    y = os.path.join(SON, "%s_%s" % (onek, tanim.split("=")[1].split("@")[0]))
    if os.path.exists(y + ".npz") or os.path.exists(y + ".jsonl"):
        e, YU.PC = YU.PC, SON
        try: return _eski(onek, tanim, T, fps, g, a)
        finally: YU.PC = e
    return _eski(onek, tanim, T, fps, g, a)
YU.kol_oku = kol_oku


def kural_metni(t, fps):
    """Hazir kuralin (rules.RULE_DEFS) ozetin birimleriyle yazili hali"""
    d = R.RULE_DEFS.get(t)
    if d is None or not d.get("enabled", True):
        return "no rule"
    h, n = d["th"], " for at least %.1f s" % (d["n"] / fps)
    if "conf" in h: return "detector confidence of a %s is %.2f or more%s" % (t.replace("skateboarding", "skateboard"), h["conf"], n)
    return {"running": lambda: "fastest person is at %.1f m/s or more%s" % (h["spd"] * BOY, n),
            "loitering": lambda: "a person stays around the same spot for %.0f s or more" % h["dwell"],
            "falling": lambda: "a person suddenly loses %.0f%% of their height or more, or height to width is %.1f or less%s" % (100 * h["drop"], h["lie"], n),
            "fighting": lambda: "two people are within %.1f m and move against each other at %.1f m/s or more%s" % (h["dist"] * BOY, h["relv"] * BOY, n),
            "throwing": lambda: "at least one small fast object%s" % n,
            "jumping": lambda: "a body moves up and down by %.2f m or more%s" % (h["osc"] * BOY, n),
            "dancing": lambda: "posture change is %.1f per second or more%s" % (h["rate"], n),
            "too_close": lambda: "tallest person fills %.0f%% of the picture or more%s" % (100 * h["hfrac"], n)}[t]()


EK_B = ("- Numeric rules: each alert above also has a simple numeric rule. The rules are generic and were not tuned for this site, so a rule can be met by a normal situation and can miss a real one. "
        "Score the observation against the rules, then decide which alert, if any, really applies.")
EK_S = EK_B + "\n- rule_results: the rules already checked by software over the last second and a half. MET gives how long the limit was exceeded and the strongest value relative to the limit; not met gives how close the strongest value came to the limit."


def sozlesme(ds):
    s = dict(K.sozlesme_yukle(ds)); fps = C.get_dataset_cfg(ds)["fps"]
    s["alerts"] = {t: "%s. Rule: %s" % (v, kural_metni(t, fps)) for t, v in s["alerts"].items()}
    return s


def kural_sonucu(S, f, turler, fps):
    """S: [T, K] hazir kural puanlari (nedensel). Son 1,5 s'nin yazili sonucu."""
    w = S[max(f - int(round(ADIM * fps)) + 1, 0):f + 1]; r = {}
    for j, t in enumerate(turler):
        if kural_metni(t, fps) == "no rule": r[t.replace("_", " ")] = "no rule"; continue
        m, u = float(w[:, j].max()), float((w[:, j] >= 0.5).sum()) / fps
        r[t.replace("_", " ")] = ("MET for %.1f s, %.1f%s times the limit" % (u, 1 + (m - 0.5) / 0.5, " or more" if m >= 0.9999 else "")) if u > 0 else "not met, %d%% of the limit" % round(100 * min(m / 0.49, 1))
    return "rule_results: " + json.dumps(r)


def r0(k):
    z = np.load(os.path.join(EK.KOK, "%s_R0.npz" % k)); return {v: z[v] for v in z.files}


def hazirla(kol, k):
    ds = k.replace("_normal", ""); W = S1.pencereler(k, ADIM); D = [w for w in W if not w["bos"]]
    s0 = K.sozlesme_yukle(ds); fps, tur = C.get_dataset_cfg(ds)["fps"], list(s0["alerts"])
    M = [Z.metin(w["o"]) for w in D]
    if kol == "S30": return ds, W, D, s0, M, ""
    if kol == "KS1":
        A = r0(k); M = [m + "\n" + kural_sonucu(A[w["vid"]], w["f"], tur, fps) for m, w in zip(M, D)]
    return ds, W, D, sozlesme(ds), M, EK_S if kol == "KS1" else EK_B


def kos(kol, kumeler, m=None):
    import pc_kos as PK
    m = m or PK.ac(None)
    for k in kumeler:
        y = os.path.join(SON, "%s_%s.jsonl" % (k, kol))
        if os.path.exists(y): print("var", y); continue
        ds, W, D, s, M, ek = hazirla(kol, k); t0 = time.time()
        lg = S1.skorla_izinli(m, ds, s, [w["vid"] for w in D], M, ADIM, ek, "eski")
        S = {(w["vid"], w["f"]): (x, l) for w, x, l in zip(D, S1.uyari(S1.olasilik(lg)), lg)}
        with open(y + ".part", "w", encoding="utf-8") as f:
            f.write(json.dumps({"kol": kol, "sozlesme": ds, "duzen": "s1 eski", "turler": list(s["alerts"]), "adim_s": ADIM, "nerede": "PC"}) + "\n")
            for w in W:
                x, l = S.get((w["vid"], w["f"]), (np.zeros(len(s["alerts"])), None))
                f.write(json.dumps({"vid": w["vid"], "f": w["f"], "T": w["T"], "p": [round(float(v), 5) for v in x], "ms": None, "lg": None if l is None else [round(float(v), 3) for v in l]}) + "\n")
        os.replace(y + ".part", y)
        print(kol, k, "pencere", len(W), "dolu", len(D), "sure %.0f s" % (time.time() - t0), flush=True)


def onay(kumeler):
    for k in kumeler:
        ds = k.replace("_normal", ""); fps = C.get_dataset_cfg(ds)["fps"]; A = r0(k); T = {v: len(s) for v, s in A.items()}
        B = kol_oku(k, "S30=S30", T, fps)[1]; n, o = int(round(2.6 * fps)), {}
        for v, a in A.items():
            u = np.r_[0, np.cumsum(a.max(1) >= 0.5)]; i = np.arange(len(a)); g = u[i + 1] - u[np.maximum(i + 1 - n, 0)] > 0
            o[v] = (B[v] * g[:, None]).astype(np.float32)
        np.savez_compressed(os.path.join(SON, "%s_KO1.npz" % k), **o); print("KO1", k)


def denk():
    import pc_kos as PK
    m = PK.ac(None); _, W, D, s, M, ek = hazirla("S30", "avenue"); i = list(range(0, len(D), 5))
    lg = S1.skorla(m, s, [M[j] for j in i], ADIM, ek, "eski"); E = {}
    for l in open(os.path.join(S1.PC, "avenue_S30.jsonl"), encoding="utf-8"):
        d = json.loads(l)
        if "vid" in d: E[(d["vid"], d["f"])] = d["p"]
    p = S1.uyari(S1.olasilik(lg)); q = np.array([E[(D[j]["vid"], D[j]["f"])] for j in i])
    print("denk: pencere %d, en buyuk olasilik farki %.4f, ayni uyari karari %.3f" % (len(i), np.abs(p - q).max(), np.mean((p.max(1) >= .5) == (q.max(1) >= .5))))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "denk": denk()
    elif a[0] == "goster":
        ds, W, D, s, M, ek = hazirla("KS1", a[1]); on, dal = S1.istem(s, ADIM, ek, "eski"); print(on + "".join(dal(M[40])))
    elif a[0] == "kos": kos(a[1], a[2:])
    elif a[0] == "onay": onay(a[1:])
    elif a[0] == "esik":
        EY = os.path.join(BU, "esikler.json"); E = json.load(open(EY)) if os.path.exists(EY) else {}
        for i in range(1, 100):
            d = [EE.dakika(a[1], ds, i / 100.0) for ds in ("shanghaitech", "avenue")]
            if np.mean(d) <= 10: break
        E[a[1]] = i / 100.0; json.dump(E, open(EY, "w")); print(a[1], "esik %.2f, olaysiz kayitta %.1f / %.1f dk/saat" % (i / 100.0, d[0], d[1]))
    elif a[0] == "tasi":
        e = json.load(open(os.path.join(BU, "esikler.json")))[a[1]]
        for k in a[2:]:
            T = {v: len(s) for v, s in r0(k).items()}; X = kol_oku(k, "x=" + a[1], T, C.get_dataset_cfg(k.replace("_normal", ""))["fps"])[1]
            np.savez_compressed(os.path.join(SON, "%s_%se.npz" % (k, a[1])), **{v: np.where(x > 0, EE.kaydir(x, e), 0).astype(np.float32) for v, x in X.items()})
        print("tasindi", a[1], e)
    elif a[0] == "puan":
        import temiz_test as TT
        KL = ["KS1e", "KB1e", "KO1e"]; ES = ["R0A", "Ce", "S30e", "SC30e", "Msde"]
        sys.argv = ["temiz_test.py", "--kume"] + a[2:] + ["--boot", "2000", "--cikti", "../../deney_kural_bilen/" + a[1], "--kol"] + ["%s=%s" % (k, k) for k in KL + ES] + \
                   ["--cift"] + ["%s:%s" % (x, y) for x in KL for y in ("S30e", "R0A", "R0", "Ce")] + ["KS1e:KB1e", "KS1e:SC30e"]
        TT.main()
