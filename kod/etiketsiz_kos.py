# -*- coding: utf-8 -*-
"""Etiketsiz kollarin kosusu ve ortak degerlendirmesi.

1) python3 etiketsiz_kos.py skor  --dataset shanghaitech            -> R0 ve C skorlari (etiket OKUNMAZ)
2) python3 etiketsiz_kos.py deger --dataset shanghaitech --s0 ad=dosya.jsonl [...] [--gecikme-ms 1500]
   Etiketler yalnizca 2. adimda, skor dosyalari yazildiktan sonra okunur; skor dosyalarinin SHA-256 ozeti sonuca yazilir.
"""
import argparse
import glob
import hashlib
import json
import multiprocessing as mp
import os

import numpy as np

import common as C
import etiketsiz_deger as D
import features as F
import izin as IZ
import kurallar_c as KC
import rules as R
import s0_kos as S0

KOK = os.path.join(C.SONUC, "etiketsiz")


def kural_dosyalari(ds):
    """C: dil modelinin yalnizca metinden yazdigi kurallar; C-T: ayni protokol + etiketsiz saha istatistigi."""
    y = {"C": os.path.join(C.KOD, "kurallar", "c_%s.json" % ds), "C-T": os.path.join(C.KOD, "kurallar", "ct_%s.json" % ds)}
    return {k: v for k, v in y.items() if os.path.exists(v)}


def _bir(a):
    p, fps, ds = a
    fr = F.load_jsonl(p)
    n = max(int(d["f"]) for d in fr) + 1
    fr = F.frames_dense(fr, n, fps)
    X, P = F.compute_features(fr, fps=fps), KC.sinif_guvenleri(fr)
    cats = C.get_dataset_cfg(ds)["cats"]
    v = np.array(["v"] * n)
    r0 = R.rule_scores(X, F.FEATURE_NAMES, R.default_params(cats), cats, v)
    out = {"R0": np.asarray(r0, np.float32)}
    for ad, y in kural_dosyalari(ds).items():
        out[ad] = KC.skorla(C.load_json(y), cats, X, P, v, fps)
    vid = os.path.splitext(os.path.basename(p))[0]
    if "dog" in cats:  # R0: ozellikler arasinda kopek yok; diger varlik kurallariyla ayni esik ve sure (guven >= 0,40, 5 kare)
        o = (P[:, KC.O.COCO80.index("dog")] >= 0.40).astype(int)
        out["R0"][:, cats.index("dog")] = (np.convolve(o, np.ones(5, int))[:len(o)] >= 5)
    return vid, {k: IZ.skor(ds, vid, S) for k, S in out.items()}


def skor(a):
    cfg = C.get_dataset_cfg(a.dataset)
    for ad, y in kural_dosyalari(a.dataset).items():
        h = KC.dogrula(C.load_json(y), cfg["cats"])
        if h:
            raise SystemExit("%s kurallari hatali: %s" % (ad, h))
    ps = sorted(glob.glob(os.path.join(os.path.expanduser(a.dumps or os.path.join(C.SONUC, "dumps", a.dataset)), "*.jsonl")))
    with mp.Pool(a.jobs) as pool:
        out = pool.map(_bir, [(p, cfg["fps"], a.dataset) for p in ps], chunksize=1)
    C.ensure_dir(KOK)
    for ad in out[0][1]:
        y = os.path.join(KOK, "%s_%s.npz" % (a.dataset, ad))
        np.savez_compressed(y, **{o[0]: o[1][ad] for o in out})
        S = np.concatenate([o[1][ad] for o in out])
        print(ad, "video", len(out), "kare", len(S), "uyarili kare orani (tur basina)",
              dict(zip(cfg["cats"], np.round((S >= 0.5).mean(0), 3).tolist())), flush=True)


def _sha(y):
    with open(y, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def toplam_kural(S):
    """Secim duzeni icin ikincil uyari kurali: en olasi turun skoru, butun uyari seceneklerinin toplam olasiligi (1 - P(hicbiri))."""
    out = S.copy()
    i = np.argmax(S, 1)
    out[np.arange(len(S)), i] = np.minimum(S.sum(1), 1.0)
    return out


def kademeli(SC, S0_, fps, oran=0.3):
    """KD kolu: karar anlarinda C skoru 0.5'e en yakin olan %oran pencere S0'a gider, gerisinde C gecerlidir (etiketsiz, nedensel).

    SC, S0_: {vid: [T, K]}. Belirsizlik, son bir saniyedeki en yuksek C skorunun 0.5'e uzakligidir; esik butun pencerelerin
    dagilimindan gelir. -> ({vid: S}, S0'a giden pencere orani)
    """
    import ozet as O
    an = {v: O.karar_anlari(len(s), fps) for v, s in SC.items()}
    adim = int(round(fps))
    u = {(v, f): abs(float(SC[v][max(f - adim + 1, 0):f + 1].max()) - 0.5) for v in SC for f in an[v]}
    esik = float(np.quantile(list(u.values()), oran))
    out, n = {}, 0
    for v, s in SC.items():
        r = s.copy()
        for f in an[v]:
            if u[(v, f)] <= esik:
                n += 1
                r[f:f + adim] = S0_[v][f:f + adim]
        out[v] = r
    return out, n / float(len(u))


def ayni_ritim(S, fps, adim_s):
    """Denetim: kural ve ag skorlari da S0 gibi yalnizca karar anlarinda okunur (son 1 s'nin en yuksegi) ve sonraki karara
    kadar tutulur. Boylece S0'in ustunlugu varsa bunun yalnizca zamanda yumusatmadan gelip gelmedigi gorulur."""
    import ozet as O
    w, out = int(round(fps)), {}
    for v, s in S.items():
        r = np.zeros_like(s)
        for f in O.karar_anlari(len(s), fps, adim_s):
            r[f:] = s[max(f - w + 1, 0):f + 1].max(0)
        out[v] = r
    return out


def satir(ad, r):
    h, vk = r["grup"]["hepsi"], r["grup"]["varlik+kinematik"]
    td = r["tur_dogrulugu"]
    return "| %s | %.3f [%.3f–%.3f] | %.3f | %.2f | %.2f | %.1f | %.3f [%.3f–%.3f] | %.3f | %.3f | %.3f | %d/%d | %.3f | %.3f |" % (
        ad, h["f1"], h["ci"]["f1"][0], h["ci"]["f1"][1], h["sans"], h["yakalama"], h["kesinlik"], h["ya_dk"],
        vk["f1"], vk["ci"]["f1"][0], vk["ci"]["f1"][1], vk["sans"], r["auc_kare"], np.mean(list(r["auc_tur"].values())), td[0], td[1], r["ece"], h["f1_sayim"])


def deger(a):
    import labels as LB
    import labels_yeni as LY
    fps = C.get_dataset_cfg(a.dataset)["fps"]
    kol, ozet = {}, {}
    for ad in ("R0", "C", "C-T"):
        y = os.path.join(KOK, "%s_%s.npz" % (a.dataset, ad))
        if ad == "C-T" and not os.path.exists(y):
            continue
        z = np.load(y)
        kol[ad] = {v: z[v] for v in z.files}
        ozet[ad] = _sha(y)
    T = {v: len(s) for v, s in kol["R0"].items()}
    gk = int(round(a.gecikme_ms / 1000.0 * fps))
    for e in a.s0 or []:  # ad=dosya[@pencere araligi s[,gecikme ms]]; varsayilan: canli ritim ve olculen gecikme
        ad, y = e.split("=", 1)
        y, _, r = y.partition("@")
        r = [float(x) for x in r.split(",")] if r else [a.adim_s]
        y = os.path.expanduser(y)
        kol[ad], b = S0.s0_skor(y, T, int(round((r[1] if len(r) > 1 else a.gecikme_ms) / 1000.0 * fps)), int(round(r[0] * fps)))
        ozet[ad] = _sha(y)
        if b.get("duzen") == "secim":
            kol[ad + "+"] = {v: toplam_kural(x) for v, x in kol[ad].items()}
        if ad in (a.kd or []):  # S0 -> KD, S0-P -> KD-P, S1 -> KD1
            kd = "KD" + ("" if ad.startswith("S0") else ad[1]) + ad[2:]
            kol[kd], oran = kademeli(kol["C"], kol[ad], fps)
            print("%s: modele giden pencere orani %.2f" % (kd, oran))
    for e in (a.ek_kol or []) + (a.kol or []):  # ek_kol: etiketsiz (canli kosu); kol: etiketli (etiketli_kos.py ciktisi)
        ad, y = e.split("=", 1)
        z = np.load(os.path.expanduser(y))
        kol[ad] = {v: z[v] for v in z.files}
        ozet[ad] = _sha(os.path.expanduser(y))
    if a.ayni_ritim:
        s0adi = {e.split("=", 1)[0] for e in (a.s0 or []) + (a.ek_kol or [])}
        kol = {k: (S if k.rstrip("+") in s0adi else ayni_ritim(S, fps, a.adim_s)) for k, S in kol.items()}
    kol_vk = {}  # etiketli kollarin, varlik+kinematik grubu icin ayrica ayarlanmis halleri
    for e in a.kol or []:
        ad, y = e.split("=", 1)
        y = os.path.expanduser(y)[:-4] + "_vk.npz"
        if os.path.exists(y):
            z = np.load(y)
            kol_vk[ad] = {v: z[v] for v in z.files}
            ozet[ad + "_vk"] = _sha(y)
    if a.ayni_ritim:
        kol_vk = {k: ayni_ritim(S, fps, a.adim_s) for k, S in kol_vk.items()}
    n_tur = next(iter(kol["R0"].values())).shape[1]
    kol["Hep uyarı"] = {v: np.ones((T[v], n_tur), np.float32) for v in T}  # basvuru: hic susmayan kol
    V = sorted(T)
    if a.videolar:
        bol = C.load_json(os.path.expanduser(a.videolar))
        izin = set(v for b in a.bolme.split("+") for v in bol[b])
        V = [v for v in V if v in izin]
    print("skor ozetleri:", json.dumps({k: v[:16] for k, v in ozet.items()}))
    E_ = {}
    for v in V:
        L = LY.yukle(a.dataset, v, T[v]) if a.dataset in LY.YENI else LB.load_labels(a.dataset, v)
        assert len(L["anom"]) == T[v], "kare sayisi uyusmuyor: %s %d %d" % (v, len(L["anom"]), T[v])
        E_[v] = L
    R_ = {k: D.degerlendir({v: S[v] for v in V}, E_, a.dataset, fps, n_boot=a.boot, S_grup=kol_vk.get(k), n_sans=40) for k, S in kol.items()}
    kol.pop("Hep uyarı")
    M = ["Veri: %s, %d video, %d kare; S0 karar aralığı %.1f s, karar gecikmesi %d ms (%d kare); eşik 0,5." % (a.dataset, len(V), sum(T[v] for v in V), a.adim_s, a.gecikme_ms, gk), "",
         "| Kol | Olay F1 (hepsi) | Şans | Yakalama | Zaman kesinliği | Yanlış uyarı (dk/saat) | F1 varlık+kinematik | Şans (v+k) | AUC (kare) | AUC (tür ort.) | Tür doğruluğu | ECE | Uyarı sayımlı F1 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"] + [satir(k, r) for k, r in R_.items()]
    M += ["", "| Kol | " + " | ".join(R_["R0"]["grup"]) + " |", "|---" * (len(R_["R0"]["grup"]) + 1) + "|"]
    M += ["| %s F1 | " % k + " | ".join("%.3f" % g["f1"] for g in r["grup"].values()) + " |" for k, r in R_.items()]
    M += ["| olay sayısı | " + " | ".join(str(g["olay"]) for g in R_["R0"]["grup"].values()) + " |"]
    tur = list(R_["R0"]["auc_tur"])
    M += ["", "| AUC | " + " | ".join(tur) + " |", "|---" * (len(tur) + 1) + "|"]
    M += ["| %s | " % k + " | ".join("%.3f" % r["auc_tur"][t] for t in tur) + " |" for k, r in R_.items()]
    dok = {k: D.tur_dokumu({v: S[v] for v in V}, E_, fps) for k, S in kol.items()}
    M += ["", "Tür başına yakalanan (doğru türle yakalanan) / o türden yanlış uyarı süresi (s):", "",
          "| Tür | olay | " + " | ".join(dok) + " |", "|---" * (len(dok) + 2) + "|"]
    M += ["| %s | %d | " % (t, dok["R0"][t][0]) + " | ".join("%d (%d) / %.0f" % tuple(x[t][1:]) for x in dok.values()) + " |" for t in dok["R0"]]
    etiketli = {e.split("=", 1)[0] for e in a.kol or []}
    fark = {}
    kollar = [k for k in R_ if k != "Hep uyarı"]
    for k in kollar:  # H1: etiketsiz kollar, ayarli kurallara (R) ve kucuk aga (M) gore
        for b in sorted(etiketli):
            if k not in etiketli:
                for g in ("varlik+kinematik", "hepsi", "turlu"):
                    fark["%s-%s %s" % (k, b, g)] = D.fark_araligi(R_[k], R_[b], g, fps, n_boot=a.boot)
    for k in kollar:
        for b in ("R0", "C", "C-T"):
            if b in R_ and k not in ("R0", b) and not (k in etiketli):
                for g in ("hepsi", "turlu", "varlik+kinematik"):
                    fark["%s-%s %s" % (k, b, g)] = D.fark_araligi(R_[k], R_[b], g, fps, n_boot=a.boot)
    for c_ in a.cift or []:
        x_, b = c_.split(":")
        if x_ in R_ and b in R_:
            for g in ("hepsi", "turlu", "varlik+kinematik"):
                fark["%s-%s %s" % (x_, b, g)] = D.fark_araligi(R_[x_], R_[b], g, fps, n_boot=a.boot)
    M += ["", "Eşleştirilmiş farklar (olay F1, %95 aralık):"] + ["- %s: %+.3f [%+.3f, %+.3f]" % (k, d, c[0], c[1]) for k, (d, c) in fark.items()]
    esit = {}
    if a.esit_yakalama:  # esik dogrulama bolmesinde secilir, bu tablonun videolarinda (test) olculur
        Vd = sorted(C.load_json(os.path.expanduser(a.videolar))["val"])
        assert not set(Vd) & set(V)
        for v in Vd:
            E_[v] = LB.load_labels(a.dataset, v)
        kE = dict(kol)
        for e in a.kol or []:  # bolme dosyalarinda yalnizca test videolari var: esik ve olcum capraz dogrulama skorlariyla
            ad, y = e.split("=", 1)
            if any(v not in kol[ad] for v in Vd):
                z = np.load(os.path.expanduser(y.replace("_bolme", "_capraz")))
                kE[ad] = {v: z[v] for v in z.files}
        esit = {k: D.esit_yakalama(S, E_, Vd, V, a.dataset, fps, a.esit_yakalama, a.boot) for k, S in kE.items()}
        M += ["", "Eşit yakalama noktası (eşik %d doğrulama videosunda %.2f yakalamaya göre seçildi, bu tablonun videolarına aynen uygulandı):" % (len(Vd), a.esit_yakalama), "",
              "| Kol | Eşik | Doğrulamada yakalama | Yakalama | Yanlış uyarı dk/saat [%95] | Zaman kesinliği | Olay F1 |", "|---|---|---|---|---|---|---|"]
        M += ["| %s | – | en çok %.2f | – | – | – | – |" % (k, e["en_yuksek_yakalama"]) if e["esik"] is None else
              "| %s | %.3f | %.2f | %.2f | %.1f [%.1f–%.1f] | %.2f | %.3f |" % (k, e["esik"], e["secim_yakalama"], e["yakalama"], e["ya_dk"],
                                                                            e["ci"]["ya_dk"][0], e["ci"]["ya_dk"][1], e["kesinlik"], e["f1"]) for k, e in esit.items()]
    print("\n".join(M))
    y = os.path.join(KOK, "%s_sonuc%s" % (a.dataset, a.ek))
    C.save_json(y + ".json", {"skor_sha256": ozet, "gecikme_ms": a.gecikme_ms, "sonuc": D.temiz(R_), "esit_yakalama": esit, "fark": fark, "tur_dokumu": dok})
    with open(y + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(M) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k")
    q, d = sp.add_parser("skor"), sp.add_parser("deger")
    for p in (q, d):
        p.add_argument("--dataset", required=True)
    q.add_argument("--dumps")
    q.add_argument("--jobs", type=int, default=6)
    d.add_argument("--s0", nargs="*")
    d.add_argument("--kol", nargs="*", help="etiketli kollar: ad=dosya.npz")
    d.add_argument("--ek-kol", nargs="*", help="etiketsiz ek kollar: ad=dosya.npz (canli_skor.py)")
    d.add_argument("--kd", nargs="*", help="kademeli kolda kullanilacak S0 kosularinin adlari")
    d.add_argument("--cift", nargs="*", help="ayrica farki alinacak kol ciftleri, or. S0-P:S0")
    d.add_argument("--gecikme-ms", type=float, default=0)
    d.add_argument("--adim-s", type=float, default=1.5, help="S0 kararlarinin araligi (canli olcumden)")
    d.add_argument("--videolar")
    d.add_argument("--ayni-ritim", action="store_true", help="denetim tablosu: S0 disindaki kollar da ayni ritimde karar verip tutar")
    d.add_argument("--bolme", default="test", help="test | train+val")
    d.add_argument("--boot", type=int, default=1000)
    d.add_argument("--esit-yakalama", type=float, default=0, help="ornek 0.8: ikinci calisma noktasi (--videolar ve --bolme test ile)")
    d.add_argument("--ek", default="")
    a = ap.parse_args()
    {"skor": skor, "deger": deger}[a.k](a)
