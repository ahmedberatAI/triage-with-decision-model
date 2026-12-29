# -*- coding: utf-8 -*-
"""Yeni modullerin oz-testi (sentetik izler; model, DeepStream ve gercek veri gerekmez): python3 selftest_s0.py"""
import json
import os
import shutil
import sys
import tempfile
import time

import numpy as np

import common as C
import etiketsiz_deger as D
import evaluate as E
import features as F
import kurallar_c as KC
import ozet as O
import rules as R
import s0_kos as S0
import selftest as T0

SONUC = []


def kontrol(ad, kosul, ek=""):
    SONUC.append(bool(kosul))
    print("[%s] %s %s" % ("GECTI" if kosul else "KALDI", ad, "" if kosul else ek), flush=True)


def ozet_testleri():
    fr, L = T0.synth_video("running", 7)
    W = O.video_ozetleri(fr, 25.0)
    kontrol("saniyede bir karar", [w[0] for w in W] == list(range(24, 250, 25)), str([w[0] for w in W]))
    J = [json.loads(w[2]) for w in W]
    kontrol("kosu penceresinde hiz yuksek", J[5]["fastest_person_m_s"] > 3.0 > 1.8 > J[1]["fastest_person_m_s"],
            str([j["fastest_person_m_s"] for j in J]))
    kontrol("gecmis hizlar onceki pencerelerden", J[5]["fastest_before_m_s"][-1] == J[4]["fastest_person_m_s"])
    # nedensellik: gelecekteki kareler degisince gecmis ozetler degismez
    fr2 = fr[:125] + [dict(f, objs=[]) for f in fr[125:]]
    W2 = O.video_ozetleri(fr2, 25.0)
    kontrol("nedensel (gelecek kareler etkisiz)", [w[2] for w in W[:5]] == [w[2] for w in W2[:5]])
    kontrol("nesnesiz pencere bos sayilir", W2[-1][1] and not W[0][1])
    fb, _ = T0.synth_video("bicycle", 3)
    jb = json.loads(O.video_ozetleri(fb, 25.0)[5][2])
    kontrol("bisiklet adi ve guveni yazilir", any(o["type"] == "bicycle" and o["confidence"] > 0.3 for o in jb["objects"]), str(jb["objects"]))
    kontrol("ozet kisa (< 700 karakter)", max(len(w[2]) for w in W) < 700, str(max(len(w[2]) for w in W)))


def kural_testleri():
    fr, _ = T0.synth_video("running", 7)
    X, P = F.compute_features(fr, fps=25.0), KC.sinif_guvenleri(fr)
    v = np.array(["a"] * len(fr))
    k = {"alerts": {"running": {"any": [{"all": [["spd_person_max", ">=", 1.8]], "hold_s": 0.2}]}}}
    s = KC.skorla(k, ["running", "car"], X, P, v, 25.0)
    kosul = X[:, F.fidx("spd_person_max")] >= 1.8
    bek = R.run_length(kosul, np.array([0])) >= 5
    kontrol("hold_s ve esik dogru uygulanir", np.array_equal(s[:, 0] >= 0.5, bek))
    kontrol("tanimsiz tur skoru sifir", not s[:, 1].any())
    # iki video arasinda sureklilik tasinmaz
    v2 = np.array(["a"] * 150 + ["b"] * 100)
    s2 = KC.skorla(k, ["running"], X, P, v2, 25.0)
    kontrol("sureklilik video sinirinda sifirlanir", s2[150, 0] < 0.5)
    for a in ("shanghaitech", "avenue"):
        kontrol("c_%s.json gecerli" % a, not KC.dogrula(C.load_json(os.path.join(C.KOD, "kurallar", "c_%s.json" % a)), C.get_dataset_cfg(a)["cats"]))
    kontrol("hatali kural yakalanir", KC.dogrula({"alerts": {"car": {"any": [{"all": [["yok", ">=", 1]]}]}}}, ["car"]) != [])


def s0_testleri(tmp):
    y = os.path.join(tmp, "s0.jsonl")
    with open(y, "w") as f:
        f.write(json.dumps({"turler": ["x", "y"]}) + "\n")
        for fr, p in ((24, [0.9, 0.1]), (49, [0.2, 0.3])):
            f.write(json.dumps({"vid": "v", "f": fr, "T": 60, "p": p}) + "\n")
    S, _ = S0.s0_skor(y, {"v": 60})
    s = S["v"][:, 0]
    kontrol("ilk karardan once skor 0", not s[:24].any())
    kontrol("son karar tutulur", np.allclose(s[24:49], 0.9) and np.allclose(s[49:], 0.2))
    S, _ = S0.s0_skor(y, {"v": 60}, gecikme_kare=10)
    kontrol("karar gecikmesi kaydirilir", S["v"][33, 0] == 0 and np.isclose(S["v"][34, 0], 0.9))
    y2 = os.path.join(tmp, "s0b.jsonl")  # iki ritim ayni dosyada: 24 karede bir ve 36 karede bir
    with open(y2, "w") as f:
        f.write(json.dumps({"turler": ["x"]}) + "\n")
        for fr in (23, 35, 47, 71):
            f.write(json.dumps({"vid": "v", "f": fr, "T": 90, "p": [fr / 100.0]}) + "\n")
    a, b = S0.s0_skor(y2, {"v": 90}, 0, 24)[0]["v"][:, 0], S0.s0_skor(y2, {"v": 90}, 0, 36)[0]["v"][:, 0]
    kontrol("ritim suzgeci: 24 kare", np.allclose(a[[22, 23, 46, 47, 71]], [0, .23, .23, .47, .71]))
    kontrol("ritim suzgeci: 36 kare", np.allclose(b[[34, 35, 70, 71]], [0, .35, .35, .71]))


def ritim_testleri():
    import etiketli_kos as EL
    import etiketsiz_kos as EK
    s = np.zeros((100, 2), np.float32)
    s[20, 0], s[40:44, 1], s[60, 0] = 0.9, 0.7, 0.8  # 20: 0-23 penceresinde; 40-43: 24-47; 60: 48-71
    r = EK.ayni_ritim({"v": s}, 24.0, 1.0)["v"]
    kontrol("ayni ritim: son 1 s'nin en yuksegi tutulur", not r[:23].any() and np.allclose(r[23:47, 0], 0.9) and np.allclose(r[47:71, 1], 0.7)
            and not r[47:71, 0].any() and np.allclose(r[71:95, 0], 0.8) and not r[95:].any())
    r = EK.ayni_ritim({"v": s}, 24.0, 1.5)["v"]  # karar anlari 35, 71; pencere yine 1 s
    kontrol("ayni ritim: 1.5 s'de pencere disi kare gorulmez", np.allclose(r[35:71, 0], 0.9) and np.allclose(r[71:, 0], 0.8) and not r[:, 1].any())
    rng, en = np.random.RandomState(3), 0.0
    for _ in range(60):
        n = [rng.randint(1, 90) for _ in range(rng.randint(1, 5))]
        vv = np.concatenate([["v%d" % i] * k for i, k in enumerate(n)])
        blok = lambda q: np.concatenate([np.repeat(rng.rand(k // 7 + 1) < q, 7)[:k] for k in n])  # noqa: E731
        ya, al = blok(0.3), blok(0.4) ^ (rng.rand(sum(n)) < 0.05)
        yg = ya & np.concatenate([np.repeat(rng.rand(k // 7 + 1) < 0.7, 7)[:k] for k in n])  # olaylarin bir bolumu gruba girer
        ke = np.cumsum([0] + n)
        m = D.olcut(sum(D.sayim(yg[a:b], ya[a:b], al[a:b], 24.0) for a, b in zip(ke[:-1], ke[1:])), 24.0)["f1"]
        en = max(en, abs((m if np.isfinite(m) else 0.0) - EL.OlayF1(yg, ya, vv, 24.0)(al)))
    kontrol("ayar aramasindaki hizli F1 = degerlendirmedeki F1", en < 1e-12, str(en))
    ad = ["bicycle", "running"]  # ayar aramasi: bisiklet guveni yalnizca olayda yuksek, kosu kurali hep yanlis
    X = np.zeros((400, F.D), np.float32)
    X[100:160, F.fidx("conf_bicycle")] = 0.3
    X[::9, F.fidx("spd_person_max")] = 5.0
    ya = np.zeros(400, int); ya[100:160] = 1
    p = R.default_params(ad); p["cats"]["running"]["n"] = 1
    p, f = EL.olay_ayari(X, ya, np.stack([ya, 0 * ya], 1), np.array(["v"] * 400), p, ad, 24.0)
    kontrol("olay ayari dogru esigi bulur, zararli kurali kapatir", f == 1.0 and p["cats"]["bicycle"]["th"]["conf"] <= 0.3 and not p["cats"]["running"]["enabled"], str(p))
    ad = ["bicycle", "falling"]
    q, _ = EL.olay_ayari(X, ya, np.stack([ya, 0 * ya], 1), np.array(["v"] * 400), R.default_params(ad), ad, 24.0, hedef="vk")
    kontrol("grup ayarinda grup disi kural kapali", q["cats"]["bicycle"]["enabled"] and not q["cats"]["falling"]["enabled"], str(q))


def canli_testleri():
    import canli
    fr, _ = T0.synth_video("bicycle", 5)

    class Sahte(object):
        turler, duzen, gelen = ["x", "y"], "secim", []

        def karar(self, metin):
            self.gelen.append(metin)
            return [0.2, 0.9], {"toplam_ms": 1.0, "ozet_tok": 10}
    m = Sahte()
    k = canli.S0Karar(m, 25.0)
    cik = []
    for i, x in enumerate(fr):
        x = dict(x, pl_ms=600.0 if 40 <= i < 90 else 40.0)  # 40-89: hat kameranin gerisinde
        cik.append(k.step(x))
        while k.mesgul:
            time.sleep(0.0005)
    b = k.bitir()
    kf = [q["f"] for q in b["karar"]]
    kontrol("canli: ilk pencere 1 s dolunca", kf[0] == 24, str(kf))
    kontrol("canli: hat geride iken pencere kesilmez, yetisince kesilir", not [f for f in kf if 40 <= f < 90] and 90 in kf, str(kf))
    kontrol("canli: pencereler en az 1 s aralikli", min(np.diff(kf)) >= 25, str(kf))
    kontrol("canli: karar gelene kadar 0, sonra son karar tutulur", cik[24]["score"] == 0.0 and cik[25]["score"] == 0.9 and cik[60]["cat"] == 2)
    kontrol("canli: ozetler cevrimdisi yolla ayni", m.gelen[0] == O.video_ozetleri(fr, 25.0)[0][2])
    # S0-P'nin ozetiyle: ilk pencere 1 s dolunca kesilir; o ana kadarki karelerin cevrimdisi ozetiyle ayni olmali
    import ozet_p as OP
    m2 = Sahte(); m2.gelen = []
    k2 = canli.S0Karar(m2, 25.0, tepe=True)
    for i, x in enumerate(fr[:60]):
        k2.step(dict(x, pl_ms=0.0))
        while k2.mesgul and not k2.hata:
            time.sleep(0.001)
    r2 = k2.bitir()
    kontrol("canli, tepe ozet: hata yok ve cevrimdisi yolla ayni", r2["hata"] is None and m2.gelen[0] == OP.video_ozetleri(fr[:25], 25.0, 1.0)[0][2] and m2.gelen[0] != m.gelen[0], str(r2["hata"]))


def deger_testleri():
    ad = C.CATS_AVE  # bicycle dancing running throwing too_close
    T, fps = 400, 25.0  # pay: 12 kare once, 50 kare sonra
    ya, Y = np.zeros(T, np.int8), np.zeros((T, 5), np.int8)
    Y[40:60, 0] = 1; Y[300:320, 2] = 1; ya[40:60] = 1; ya[300:320] = 1
    s = np.zeros((T, 5), np.float32)
    s[45:50, 0] = 0.9; s[200:205, 0] = 0.8; s[305:310, 0] = 0.7  # bisiklet uyarilari: dogru, yanlis, kosu olayinda
    Et = {"v": {"anom": ya, "cats": Y, "cat_names": ad}}
    r = D.degerlendir({"v": s}, Et, "avenue", fps, n_boot=20, n_sans=5)
    g = r["grup"]
    kontrol("grup: bisiklet 1/1 yakalandi", g["varlik"]["olay"] == 1 and g["varlik"]["yakalama"] == 1.0)
    kontrol("grup: baska turden olaydaki uyari yok sayilir", g["varlik"]["kesinlik"] == 0.5 and g["varlik"]["f1"] == 0.667, str(g["varlik"]))
    kontrol("hepsi: 2/2 olay, 10 dogru ve 5 yanlis kare", (g["hepsi"]["olay"], g["hepsi"]["yakalama"], g["hepsi"]["kesinlik"], g["hepsi"]["f1"]) == (2, 1.0, 0.667, 0.8), str(g["hepsi"]))
    kontrol("hepsi: yanlis uyari suresi, normal surenin payi", abs(g["hepsi"]["ya_dk"] - 60 * 5 / 236.0) < 0.06, str(g["hepsi"]["ya_dk"]))
    m = E.event_metrics(ya, s.max(1), np.array(["v"] * T), 0.5, fps)
    kontrol("sayimli F1 = evaluate.py", abs(m["event_f1"] - g["hepsi"]["f1_sayim"]) < 1e-3)
    kontrol("sans duzeyi olcuden dusuk", 0 <= g["hepsi"]["sans"] < g["hepsi"]["f1"], str(g["hepsi"]["sans"]))
    kontrol("tur dogrulugu 1/2", r["tur_dogrulugu"] == [1, 2], str(r["tur_dogrulugu"]))
    kontrol("tur dokumu", D.tur_dokumu({"v": s}, Et, fps)["bicycle"] == [1, 1, 1, 0.2] and D.tur_dokumu({"v": s}, Et, fps)["running"] == [1, 1, 0, 0.0], str(D.tur_dokumu({"v": s}, Et, fps)))
    bos = D.degerlendir({"v": np.zeros((T, 5), np.float32)}, Et, "avenue", fps, n_boot=0)
    kontrol("uyarisiz kol F1 = 0", bos["grup"]["hepsi"]["f1"] == 0)
    hep = D.degerlendir({"v": np.ones((T, 5), np.float32)}, Et, "avenue", fps, n_boot=0)["grup"]["hepsi"]
    kontrol("hic susmayan kol: kesinlik = olay suresinin payi, saatte 60 dk yanlis", abs(hep["kesinlik"] - 40 / 276.0) < 1e-3 and hep["ya_dk"] == 60 and hep["f1_sayim"] == 1.0, str(hep))
    gec = np.zeros((T, 5), np.float32); gec[340:360, 2] = 0.9; gec[100:115, 0] = 0.9  # olaydan 0.8 s sonra baslayan; pay icinde biten
    h = D.degerlendir({"v": gec}, Et, "avenue", fps, n_boot=0)["grup"]["hepsi"]
    kontrol("2 s'lik pay: olaya sayilir, pay disina tasan kare yanlistir", h["yakalama"] == 1.0 and abs(h["ya_dk"] - 60 * 5 / 236.0) < 0.06, str(h))
    f, ci = D.fark_araligi(r, r, "hepsi", fps, n_boot=20)
    kontrol("kendisiyle fark 0", f == 0 and ci == [0.0, 0.0])


def boru_testi(tmp):
    """ozet komutu uctan uca (dump -> ozetler.jsonl), kare numarasi bosluklariyla."""
    d = C.ensure_dir(os.path.join(tmp, "d"))
    fr, _ = T0.synth_video("bicycle", 5)
    with open(os.path.join(d, "bicycle_0.jsonl"), "w") as f:
        for i, x in enumerate(fr):
            if i != 30:
                f.write(json.dumps(x) + "\n")
    a = type("A", (), {"dataset": "avenue", "dumps": d, "out": os.path.join(tmp, "o.jsonl"), "jobs": 1, "adim": [1.0]})
    S0.ozet_yaz(a)
    L = [json.loads(l) for l in open(a.out)]
    kontrol("ozet dosyasi 10 pencere, T=250", len(L) == 10 and L[0]["T"] == 250 and L[0]["vid"] == "bicycle_0")
    a.adim = [1.0, 1.5]
    S0.ozet_yaz(a)
    L2 = [json.loads(l) for l in open(a.out)]
    kontrol("iki ritim: 10 + 6 pencere, sirali, 1 s pencereleri degismez", [w["f"] for w in L2] == sorted([w["f"] for w in L] + [37, 75, 113, 151, 189, 227])
            and [w for w in L2 if w["f"] % 25 == 24] == L, str([w["f"] for w in L2]))


def gorunum_testleri():
    import iki_gorunum as G
    z = np.random.RandomState(0).randn(12) * 3
    q = np.exp(z - z.max())
    kontrol("iki gorunum: ters sirada ayni yanit -> ayni olasilik", np.abs(G.birlestir(z, z[::-1]) - (q / q.sum())[1:]).max() < 1e-12)
    b = np.zeros(12)
    b[0] = 2.0
    p = G.birlestir(b, b)
    kontrol("iki gorunum: 'A' harfine egilim ilk ve son secenege esit dagilir", abs(p[-1] - (1 - p.sum())) < 1e-12)


def canli_skor_testi():
    import canli_skor as CS
    kr = [{"f": 23, "kareden_karara_ms": 1000.0, "p": [0.9, 0.0]}, {"f": 60, "kareden_karara_ms": 990.0, "p": [0.0, 0.7]}]
    kareler = [{"f": i, "pl_ms": 40.0, "dec": {"kf": -1 if i < 47 else 23 if i < 84 else 60 if i < 100 else 90, "score": 0}} for i in range(120)]
    S = CS.skor(kr, kareler, 2, 24)
    kontrol("canli skor: karar kamera anindan 1 s sonra gecerli, sonra tutulur", S[46].max() == 0 and abs(S[47, 0] - 0.9) < 1e-6 and abs(S[83, 0] - 0.9) < 1e-6 and abs(S[84, 1] - 0.7) < 1e-6)
    kontrol("canli skor: bos pencere uyariyi kapatir (hat gecikmesi kadar sonra)", abs(S[90, 1] - 0.7) < 1e-6 and S[91:].max() == 0)


def tepe_ozet_testi():
    import ozet_p as OP
    kontrol("suren uc: tek karelik sivri deger sayilmaz", OP.suren_uc([1, 9, 1, 3, 3, 3, 1], 3) == 3 and OP.suren_uc([3, 0, 3, 1, 1, 1, 3], 3, True) == 1)
    kontrol("suren uc: kisa dizi", OP.suren_uc([2, 5], 6) == 2 and OP.suren_uc([4], 6) == 4)
    # 1.7 birim boylu kisi kosarak gecer ve pencere bitmeden goruntuden cikar
    fr = [{"f": i, "t": i / 24.0, "W": 1000, "H": 500, "an": {}, "objs": [{"id": 1, "c": 0, "p": 0.9, "x": 100.0 + 12 * i, "y": 200.0, "w": 40.0, "h": 100.0}] if i < 27 else []} for i in range(72)]
    a, b = json.loads(O.video_ozetleri(fr, 24.0, 1.5)[0][2]), json.loads(OP.video_ozetleri(fr, 24.0, 1.5)[0][2])
    kontrol("pencere bitmeden cikan kosucu: eski ozette yok, yenisinde var", "fastest_person_m_s" not in a and b["people"] == 1 and abs(b["fastest_person_m_s"] - 12 * 24 / 100.0 * 1.7) < 0.1, "%s %s" % (a, b))
    c = OP.video_ozetleri(fr, 24.0, 1.5)[1]
    kontrol("kosucu sonraki pencereye tasinmaz, 'once' alaninda gorunur", c[1] and json.loads(c[2])["people"] == 0, str(c))


def esit_yakalama_testi():
    import etiketsiz_deger as D
    ad = D.GRUP["avenue"]["varlik"] + D.GRUP["avenue"]["kinematik"] + D.GRUP["avenue"]["algi_agir"] + D.GRUP["avenue"]["yakinlik"]
    S, E_ = {}, {}
    # her videoda bir olay (100-149); skorlar 0.9, 0.7, 0.5, 0.3, 0.1 ve olay disinda sabit 0.2'lik bir tepe
    for i, x in enumerate((0.9, 0.7, 0.5, 0.3, 0.1)):
        s, c, an = np.zeros((400, len(ad)), np.float32), np.zeros((400, len(ad)), np.uint8), np.zeros(400, np.uint8)
        an[100:150] = 1; c[100:150, 0] = 1; s[120:130, 0] = x; s[300:310, 1] = 0.2
        S["v%d" % i], E_["v%d" % i] = s, {"anom": an, "cats": c, "cat_names": ad}
    V = sorted(S)
    t, y = D.esik_sec(S, E_, V, 25, 0.8)
    kontrol("esit yakalama: 5 olayin 4'u icin esik 0.3", abs(t - 0.3) < 1e-6 and abs(y - 0.8) < 1e-9, "%s %s" % (t, y))
    r = D.esit_yakalama(S, E_, V, V[2:], "avenue", 25, 0.8, n_boot=20)
    kontrol("esit yakalama: secilen esik diger videolarda aynen kullanilir", abs(r["yakalama"] - 2 / 3.0) < 1e-3 and r["ya_saat"] == 0, str(r))
    S["v0"][:] = 0; S["v1"][:] = 0
    r = D.esit_yakalama(S, E_, V, V[2:], "avenue", 25, 0.8, n_boot=0)
    kontrol("esit yakalama: ulasilamayan hedef belirtilir", r == {"esik": None, "en_yuksek_yakalama": 0.6}, str(r))


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="s0test_")
    try:
        ozet_testleri(); kural_testleri(); s0_testleri(tmp); deger_testleri(); ritim_testleri(); canli_testleri(); boru_testi(tmp); gorunum_testleri(); canli_skor_testi(); esit_yakalama_testi(); tepe_ozet_testi()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d/%d test gecti" % (sum(SONUC), len(SONUC)))
    sys.exit(0 if all(SONUC) else 1)
