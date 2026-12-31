# -*- coding: utf-8 -*-
"""Raporun sonuc tablolari ve grafikleri: butun sayilar sonuc dosyalarindan (sonuclar/pc/*.json, canli ozetler) okunur, elle girilmez.
  python tablo_uret.py        -> tablo/*.tex, sekil/*.pdf (dosyasi olmayan parca atlanir)"""
import json
import os

BU = os.path.dirname(os.path.abspath(__file__))
PC = os.path.join(BU, "..", "sonuclar", "pc")


def oku(ad, kok=PC):
    y = os.path.join(kok, ad)
    return json.load(open(y, encoding="utf-8")) if os.path.exists(y) else None


def v(x, n=3, isaret=False):
    """Turkce ondalik; eksi isareti matematik eksisi"""
    if x is None or x != x:
        return "--"
    s = ("%+.*f" if isaret else "%.*f") % (n, x)
    if float(s) == 0:
        s = s.replace("-", "").replace("+", "")
    return s.replace(".", ",").replace("-", "$-$").replace("+", "+")


def ar(a, n=3, isaret=False):
    return "[%s; %s]" % (v(a[0], n, isaret), v(a[1], n, isaret))


AD = {"He": "Hareket algılama", "R0": "Hazır kurallar", "R0A": "Ayarlanan kurallar", "NKe": "Tek sınıf (k-EYK)", "OKe": "Kare tahmini", "Ce": "Yazılan kurallar", "S30e": "Karar modeli",
      "SC30e": "Birleşim (ilk tasarım)", "Rortak": r"Taşınan etiketli kurallar\textsuperscript{a}", "Msde": "Küçük ağ (benzetimle eğitilmiş)", "HEP": "Hiç susmayan sistem (taban)"}


def yaz(ad, s):
    with open(os.path.join(BU, "tablo", ad), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print("yazildi", ad)


KOLLAR = ("He", "R0", "R0A", "NKe", "OKe", None, "Ce", "S30e", "SC30e", None, "Msde", "Rortak", "HEP")
GEL, TEM = ("shanghaitech", "avenue"), ("ucsd", "behave", "caviar")


def etiketli(dosya, kol):
    """Etiketle ayarlanan kurallarin gelistirme kumelerindeki F1'i (sonuclar/etiketsiz/*.md)"""
    import re
    return float(re.search(r"^\| %s \| ([\d.]+)" % re.escape(kol), open(os.path.join(PC, "..", "etiketsiz", dosya), encoding="utf-8").read(), re.M).group(1))


def ana():
    """Ana tablo: gelistirme kumeleri + dokunulmamis kumeler (temiz.json; yalniz UCSD'de puanlanan kollar temiz_ucsd.json)"""
    d, t, u = oku("gelistirme.json"), oku("temiz.json") or {}, oku("temiz_ucsd.json") or {}
    f = lambda D, k, a: D[k]["kume"][a][0] if k in D and a in D[k]["kume"] else None  # noqa: E731
    ET = {"shanghaitech": etiketli("shanghaitech_sonuc_capraz.md", "R"), "avenue": etiketli("avenue_sonuc_aktarim.md", "Rortak")}  # kendi sahasi: capraz dogrulama; Avenue: tasinan
    T = {}
    for k in KOLLAR:
        for a in GEL + TEM if k else ():
            T[k, a] = ET[a] if k == "Rortak" and a in GEL else f(d, k, a) if a in GEL else f(t, k, a) if f(t, k, a) is not None else f(u, k, a)
    enb = {a: max(T[k, a] for k in KOLLAR if k and T[k, a] is not None) for a in GEL + TEM}
    ort = lambda D: {k: D[k]["ortalama"][0] for k in KOLLAR if k and k in D and len(D[k]["kume"]) == (2 if D is d else 3)}  # noqa: E731
    og, ot = ort(d), ort(t)
    kalin = lambda s, e: r"\textbf{%s}" % s if e else s  # noqa: E731
    L = []
    for k in KOLLAR:
        if k is None:
            L.append(r"\midrule")
            continue
        h = [AD[k]]
        for K, D, o in ((GEL, d, og), (TEM, t, ot)):
            h += [kalin(v(T[k, a]), T[k, a] == enb[a]) for a in K]
            z = D.get(k) if k in o else None
            h.append(kalin(v(z["ortalama"][0]), o[k] == max(o.values())) + " " + ar(z["f1_aralik"]) if z else "--")
            h.append(r"\%" + v(100 * z["ortalama"][1], 0) if z else "--")
        L.append((r"\biz " if k in ("Ce", "S30e") else "") + " & ".join(h) + r"\\")          # onerilen is bolumunun iki yolu zeminli
    not_ = r"\multicolumn{10}{@{}p{17.4cm}@{}}{\scriptsize\rule{0pt}{8pt}Zeminli: önerilen iş bölümünün iki yolu. Kalın: sütundaki en yüksek değer. Yakalama, kümelerin düz ortalamasıdır. Boş hücreler: hareket algılama, tek sınıf ve kare tahmini her kameradan olaysız kayıt ister; dokunulmamış kümelerden yalnız UCSD'de vardır. \textsuperscript{a}ShanghaiTech etiketleriyle ayarlanmıştır: ShanghaiTech değeri çapraz doğrulama, ötekiler taşınmış hâlidir.}"
    yaz("ana.tex", "\n".join(L) + "\n\\bottomrule\n" + not_ + "\n")


def orman():
    """Sekil: bu calismanin yontemlerinin ayarlanan kurallara gore F1 farki; gelistirme ve dokunulmamis kumeler"""
    d, de, t, te = (oku(x) or {} for x in ("gelistirme.json", "gelistirme_ek.json", "temiz.json", "temiz_ek.json"))
    S = [("SC30e", "Birleşim", 0), ("S30e", "Karar modeli", 0), ("Ce", r"Yazılan kurallar\textsuperscript{†}", 1), ("Msde", r"Küçük ağ\textsuperscript{†}", 1)]
    x0, x1, en, sol = -0.1, 0.3, 3.0, 2.6   # eksen siniri, cizim genisligi (cm), etiket sutunu (cm)
    X = lambda f: sol + (min(max(f, x0), x1) - x0) / (x1 - x0) * en  # noqa: E731
    L, y, adim, govde = [r"\begin{tikzpicture}[x=1cm,y=1cm,font=\scriptsize]"], 0.0, 0.37, []
    for n, (bas, D, De) in enumerate((("Geliştirme kümeleri", d, de), ("Dokunulmamış kümeler", t, te))):
        govde.append(r"\node[anchor=west,inner sep=0,font=\scriptsize\itshape] at (0,%.3f) {%s};" % (y, bas))
        y -= adim
        for k, a, sonra in S:
            f, lo, hi = (De if sonra else D)[k + "-R0A"]["ortalama"]
            r, asil = "urun" if lo > 0 else "black!55", n == 1 and k == "SC30e"
            govde.append(r"\node[anchor=west,inner sep=0] at (0.12,%.3f) {%s};" % (y, r"\textbf{%s}" % a if asil else a))
            govde.append(r"\draw[%s,line width=1pt] (%.3f,%.3f) -- (%.3f,%.3f);\fill[%s] (%.3f,%.3f) circle[radius=1.8pt];" % (r, X(lo), y, X(hi), y, r, X(f), y))
            s = v(f, isaret=True) + " " + ar((lo, hi), 3, True)
            govde.append(r"\node[anchor=west,inner sep=0] at (%.3f,%.3f) {%s};" % (sol + en + 0.1, y, r"\textbf{%s}" % s if asil else s))
            y -= adim
        y -= 0.1
    alt = y + 0.1 + adim - 0.24
    for f in (-0.1, 0, 0.1, 0.2, 0.3):
        L.append(r"\draw[%s] (%.3f,0.1) -- (%.3f,%.3f);\node[anchor=north,inner sep=2pt] at (%.3f,%.3f) {%s};" % ("black!70,line width=.5pt" if f == 0 else "black!15,line width=.4pt", X(f), X(f), alt, X(f), alt, v(f, 1, True) if f else "0"))
    L.append(r"\node[anchor=north,inner sep=0] at (%.3f,%.3f) {ayarlanan kurallara göre $F_1$ farkı};" % (sol + en / 2, alt - 0.34))
    with open(os.path.join(BU, "sekil", "orman.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(L + govde + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi orman.tex")


def duyarlik():
    """Tablo: yanlis uyari siniri daralinca ortalama F1 (butce_duyarlik.py, butce_1dk.py; gelistirme ve UCSD + CAVIAR)"""
    SN = ("10", "5", "2", "1")
    b, c = ({kip: dict(oku(x)[kip], **oku(y)[kip]) for kip in ("tasinan", "saha")} for x, y in (("butce_duyarlik.json", "butce1_duyarlik.json"), ("butce_temiz.json", "butce1_temiz.json")))
    L, g = [], lambda D, kip, B, k: D[kip][B][k]["f1_ort"] if D[kip][B].get(k) else None  # noqa: E731
    for bas, D, K in (("Geliştirme kümeleri", b, ("R0A", "NK", "OK", "C", "S30", "SC30")), (r"Dokunulmamış kümeler (UCSD ve CAVIAR)", c, ("R0A", "R0", "C", "S30", "SC30"))):
        if D is c:  # ilk baslik govde3.tex'te: \\input'tan hemen sonra \\multicolumn gelemez
            L.append(r"\multicolumn{9}{@{}l}{\textit{%s}}\\" % bas)
        en = {(q, B): max(round(g(D, q, B, k) or 0, 3) for k in K) for q in ("tasinan", "saha") for B in SN}
        for k in K:
            a = {"R0A": "Ayarlanan kurallar", "R0": "Hazır kurallar", "NK": "Tek sınıf", "OK": "Kare tahmini", "C": "Yazılan kurallar", "S30": "Karar modeli", "SC30": "Birleşim"}[k]
            L.append(a + " & " + " & ".join((r"\textbf{%s}" if round(g(D, q, B, k) or 0, 3) == en[q, B] else "%s") % v(g(D, q, B, k), 2) for q in ("tasinan", "saha") for B in SN) + r"\\")
        if D is b:
            L.append(r"\addlinespace[3pt]")
    yaz("duyarlik.tex", "\n".join(L) + "\n\\bottomrule\n")


def canli(kol, kumeler=("shanghaitech", "avenue"), klasor="canli_son_%s_%s"):
    """Karttaki canli kosularin ham kayitlari (tanimlar kod/canli_son_ozet.py ile ayni). kol kural|sc: 24 Aralik; c29 klasorleri: 29 Aralik"""
    import glob

    import numpy as np
    K, M, O, ara, W, vid, kare = [], [], [], [], [], 0, 0.0

    def yer(ds, k, kl="canli_son_%s_%s"):  # 24 Aralik'ta kart kapanmisti: bilgisayara alinmis bitmis videolar
        d = os.path.join(BU, "..", "sonuclar", kl % ((ds, k) if kl.startswith("canli") else (k, ds)))
        return d if os.path.isdir(d) else d + "_kismi"
    ad = lambda d: {os.path.basename(p) for p in glob.glob(os.path.join(d, "*.jsonl")) if "00_isinma" not in p}  # noqa: E731
    for ds in kumeler:
        fps = {"shanghaitech": 24.0, "avenue": 25.0}[ds]
        d, ortak = yer(ds, kol, klasor), ad(yer(ds, "kural")) & ad(yer(ds, "sc"))  # butun duzenler ayni videolarda
        for p in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
            if os.path.basename(p) not in ortak:
                continue
            L = [json.loads(l) for l in open(p, encoding="utf-8")]
            vid, kare = vid + 1, kare + len(L) / fps
            K += [x["pl_ms"] + (x.get("dec") or x).get("lat_ms", 0.0) for x in L[int(fps):]]
            q = p.replace(".jsonl", ".karar.json")
            if os.path.exists(q):
                r = json.load(open(q, encoding="utf-8"))["karar"]
                M += [k["kareden_karara_ms"] for k in r]
                O += [k["model_ms"] for k in r]
                ara += (np.diff([k["f"] for k in r]) / fps).tolist()
        if not os.path.exists(os.path.join(d, "izleme.txt")):
            continue
        I = np.array([[float(v_) for v_ in l.split()[:6]] for l in open(os.path.join(d, "izleme.txt")) if len(l.split()) in (6, 8)])
        G = np.array([float(l.split()[6]) if len(l.split()) == 8 else -1 for l in open(os.path.join(d, "izleme.txt")) if len(l.split()) in (6, 8)])
        c = np.diff(I[:, 4:], axis=0)
        u = np.r_[False, (c.sum(1) > 0) & (c >= 0).all(1)] & (I[:, 1] > 10)  # hat calisirken (GPU yuku > %1)
        yuk = np.zeros(len(I))
        yuk[1:] = 100 * c[:, 0] / np.maximum(c.sum(1), 1)
        W.append((I[u, 1] / 10.0, yuk[u], (I[:5, 2].mean() - I[:, 2].min()) / 1024 / 1024, I[:, 3].max() / 1000, G[u & (G > 0)] / 1000))
    y = lambda x: [float(np.percentile(x, q)) for q in (50, 95, 100)] if len(x) else None  # noqa: E731
    g = np.concatenate([w[4] for w in W]) if W else []
    return {"video": vid, "dk": kare / 60, "kural": y(K), "karar": y(M), "model": y(O), "n": len(M), "ara": y(ara), "asan": sum(m > 2000 for m in M), "gpu": float(np.median(np.concatenate([w[0] for w in W]))),
            "cpu": float(np.median(np.concatenate([w[1] for w in W]))), "bellek": max(w[2] for w in W), "isi": max(w[3] for w in W), "guc": float(np.median(g)) if len(g) > 20 else None}


def xavier():
    """Tablo: kartta uc duzen. Hazir kurallar 24 Aralik kosusu, yazilan kurallar ve is bolumu 29 Aralik (sonuclar/c29_*)"""
    F = oku("c29_f1.json")
    R, Y = canli("kural"), canli("kural", klasor="c29_%s_%s")
    O = canli("od", ("shanghaitech",), "c29_%s_%s")
    assert R["video"] == Y["video"] == 21 and O["video"] == 12, (R["video"], Y["video"], O["video"])
    ms = lambda x: " / ".join(v(t, 0) for t in x[:2]) + " ms"  # noqa: E731
    sn = lambda x: " / ".join(v(t / 1000, 2) for t in x[:2]) + " s"  # noqa: E731
    f = lambda ds, k: v(F[ds]["kol"][k]["f1"]) if k in F[ds]["kol"] else "--"  # noqa: E731
    yu = lambda ds, k: v(F[ds]["kol"][k]["yanlis_dk_saat"], 1) if k in F[ds]["kol"] else "--"  # noqa: E731
    L = [("Kareden kurala\\textsuperscript{a}", ms(R["kural"]), ms(Y["kural"]), ms(O["kural"])),
         ("Kareden modele\\textsuperscript{a}", "--", "--", ms(O["karar"])),
         ("GPU yükü (ortanca)", r"\%" + v(R["gpu"], 0), r"\%" + v(Y["gpu"], 0), r"\%" + v(O["gpu"], 0)),
         ("İşlemci yükü (ortanca)", r"\%" + v(R["cpu"], 0), r"\%" + v(Y["cpu"], 0), r"\%" + v(O["cpu"], 0)),
         ("Bellek artışı", v(R["bellek"], 1) + " GiB", v(Y["bellek"], 1) + " GiB", v(O["bellek"], 1) + " GiB"),
         ("En yüksek sıcaklık", v(R["isi"], 0) + " °C", v(Y["isi"], 0) + " °C", v(O["isi"], 0) + " °C")]
    if Y["guc"] and O["guc"]:
        L.append(("Güç (ortanca)", v(R["guc"], 1) + " W" if R["guc"] else "--", v(Y["guc"], 1) + " W", v(O["guc"], 1) + " W"))
    L += [None, ("Olay $F_1$, ShanghaiTech", f("shanghaitech", "hazir"), f("shanghaitech", "yazilan"), f("shanghaitech", "is_bolumu")), ("Olay $F_1$, Avenue", f("avenue", "hazir"), f("avenue", "yazilan"), "--"),
          ("Yanlış uyarı\\textsuperscript{b}, Shanghai.", yu("shanghaitech", "hazir"), yu("shanghaitech", "yazilan"), yu("shanghaitech", "is_bolumu")), ("Yanlış uyarı\\textsuperscript{b}, Avenue", yu("avenue", "hazir"), yu("avenue", "yazilan"), "--")]
    not_ = (r"\multicolumn{4}{@{}p{8.7cm}@{}}{\scriptsize\rule{0pt}{8pt}\textsuperscript{a}Ortanca / 95. yüzdelik. \textsuperscript{b}Olayların dışında uyarıda geçen süre, dk/saat. İlk iki sütun 21 video "
            r"(9,2 dk); GPU işleri aynıdır, küçük fark ölçüm günündendir. Üçüncü sütun bunların ShanghaiTech'teki 12'si: beş tekerlekli tür tek İngilizce cümleyle, karar modelinde.}")
    yaz("xavier.tex", "\n".join(r"\midrule" if x is None else " & ".join(x) + r"\\" for x in L) + "\n\\bottomrule\n" + not_ + "\n")
    print("is bolumu:", {k: O[k] for k in ("n", "karar", "kural", "asan", "gpu")}, "| yazilan", Y["kural"], Y["gpu"])
    return R, Y, O


def cumle():
    """Tablo: tek cumleyle eklenen uyari, gercek olaylar (kavram_video.json, gomme_video.json)"""
    d, g = oku("kavram_video.json")["video"], oku("gomme_video.json")
    s, u = d["shanghaitech"], d["ucsd"]
    sat = lambda ad, a, b: " & ".join([ad, "%d" % a["yakalanan"], v(a["f1"][0]) if isinstance(a["f1"], list) else v(a["f1"]), v(a["olaysiz_dk_saat"], 1), "%d" % b["yakalanan"], v(b["f1"][0]) if isinstance(b["f1"], list) else v(b["f1"]), v(b["olaysiz_dk_saat"], 1)]) + r"\\"  # noqa: E731
    E, T = g["MiniLM-L6/en"], g["E5-small/tr"]
    L = [sat(r"\biz Karar modeli, tek cümle (İng.)", s["cumle_en"], u["cumle_en"]), sat(r"\biz Karar modeli, tek cümle (Tr.)", s["cumle_tr"], u["cumle_tr"]), sat("Karar modeli, tür başına cümle", s["bes_madde"], u["uc_madde"]), r"\midrule",
         r"Ad eşleştirme & 0 & -- & 0,0 & 0 & -- & 0,0\\", sat(r"Küçük gömme modeli (İng.)\textsuperscript{†}", E["shanghaitech"], E["ucsd"]), sat(r"Küçük gömme modeli (Tr.)\textsuperscript{†}", T["shanghaitech"], T["ucsd"]), r"\midrule",
         sat("Bulut modeli kural yazar", s["yeniden_yazilan_kural"], u["yeniden_yazilan_kural"]), sat("Kurallar baştan yazılmış", s["yazilan_kural"], u["yazilan_kural"])]
    not_ = (r"\multicolumn{7}{@{}p{8.7cm}@{}}{\scriptsize\rule{0pt}{8pt}Zeminli: önerilen kullanım. Yak.: yakalanan olay (ShanghaiTech'te 99 tekerlekli olay, UCSD'de 52 olayın tümü). Yan.: olaysız kayıtta uyarıda geçen süre, dk/saat. "
            r"\textsuperscript{†}22 (İng.) ve 118 (Tr.) milyon parametre; cümleye en yakın sınıflar, algılayıcı güveni 0,40. Sonuçlar görüldükten sonra eklendi.}")
    yaz("cumle.tex", "\n".join(L) + "\n\\bottomrule\n" + not_ + "\n")


def dil():
    """Tablo: cumle turune gore karar modeli (24 ve 29 Aralik deneyleri)"""
    import numpy as np
    K, G, g, Z, A = oku("kavram_metin.json"), oku("gunluk_dil.json"), oku("gomme_rakibi.json"), oku("sozlesme2_S30.json"), json.load(open(os.path.join(PC, "..", "..", "kod", "kurallar", "durum_sinirlari_opus.json"), encoding="utf-8"))["sinir"]

    def say(R, dil_, kos, iste):
        u = n = 0
        for q, d in R["kosul"].items():
            _, l, c = q.split("/")
            if l == dil_ and c == kos:
                p = np.array(d["p"])
                y = (1 - p[:, 0] >= 0.60) & (p[:, 1:].argmax(1) == d["sira"])
                u, n = u + int(y.sum() if iste else (~y).sum()), n + len(y)
        return u, n
    c2 = lambda a, b: "%d/%d · %d/%d" % (a + b)  # noqa: E731
    kck = lambda dl: max((x for k, x in g.items() if k.endswith("/" + dl) and "parametre" in k), key=lambda x: x["uye"] + x["ilgisiz"])  # noqa: E731
    b = {"var": [0, 0], "yok": [0, 0]}
    for q, d in G["kosul"].items():
        _, l, c = q.split("/")
        if l == "en":
            w = np.array([x[3] for x in d["pencere"]], float)
            u = np.all([(w >= x) if o == ">=" else (w <= x) for _, o, x in A[d["tur"]]], 0)
            b[c][0] += int(u.sum() if c == "var" else (~u).sum())
            b[c][1] += len(w)
    top = lambda son: tuple(sum(x[y] for k, x in Z.items() if k.startswith("yeni/") and k.endswith(son)) for y in ("uyan", "n"))  # noqa: E731
    kn, kt = kck("en"), kck("tr")
    y_ = lambda x: v(100.0 * x[0] / x[1], 0)  # noqa: E731
    k_ = lambda x: (y_((x["uye"], x["n"])), y_((x["ilgisiz"], x["n"])))  # noqa: E731
    L = [("Nesnenin adını (İng.)", y_(top("nesne+uyari")), y_(top("nesne yok")), "100", "100", "--", "--"),
         ("Nesnenin kategorisini (İng.)", y_(say(K, "en", "uye", 1)), y_(say(K, "en", "ilgisiz", 0)), *k_(kn), "100", "100"),
         ("Nesnenin kategorisini (Tr.)", y_(say(K, "tr", "uye", 1)), y_(say(K, "tr", "ilgisiz", 0)), *k_(kt), "--", "--"),
         ("Bir durumu, günlük dille (İng.)", y_(say(G, "en", "var", 1)), y_(say(G, "en", "yok", 0)), "--", "--", y_(b["var"]), y_(b["yok"])),
         ("Bir durumu, günlük dille (Tr.)", y_(say(G, "tr", "var", 1)), y_(say(G, "tr", "yok", 0)), "--", "--", "--", "--")]
    not_ = (r"\multicolumn{7}{@{}p{8.7cm}@{}}{\scriptsize\rule{0pt}{8pt}Uyarması (U) ve susması (S) gereken pencerelerde doğru yanıt, \%. Nesne satırlarında 320'şer, durum satırlarında 216 ve 240 pencere; eşik 0,60. "
            r"\textsuperscript{a}İlk satır ad eşleştirme; ötekiler gömme modeli, eşiği aynı veride en iyi seçilerek (rakibin lehine). Durum cümlelerini bağlayacağı bir nesne yoktur. \textsuperscript{b}Aynı cümlelerden bir kez yazılan sınıf listesi ve sınırlar.}")
    yaz("dil.tex", "\n".join(" & ".join(x) + r"\\" for x in L) + "\n\\bottomrule\n" + not_ + "\n")
    # sekil: kavram ve durum basina
    AK = {"hayvan": "hayvan", "silah": "silah olabilecek şey", "yiyecek": "yiyecek", "icecek": "içecek", "spor": "spor malzemesi", "elektronik": "elektronik cihaz", "mobilya": "mobilya", "ev_aleti": "atılmış ev aleti"}
    AG = {"acele": "telaşla koşan", "yerde": "yerde yatan", "yalniz": "tek başına biri", "kalabalik": "kalabalık", "oyalanan": "uzun oyalanan", "yakin": "önü kapatan"}

    def tek(R, q, dl, kos):
        x = R["kosul"]["%s/%s/%s" % (q, dl, kos)]
        p = np.array(x["p"])
        return float(((1 - p[:, 0] >= 0.60) & (p[:, 1:].argmax(1) == x["sira"])).mean())
    C_ = [r"\providecommand{\kck}{\fontsize{6.8}{7.8}\selectfont}\begin{tikzpicture}[x=1cm,y=1cm,font=\kck]"]
    for x0, sol, en, bas, AD_, R, kos in ((0.0, 1.95, 1.75, "Nesnenin kategorisi", AK, K, "uye"), (4.55, 1.55, 1.95, "Günlük dille bir durum", AG, G, "var")):
        C_.append(r"\node[anchor=west,inner sep=0,font=\kck\bfseries] at (%.2f,0.32) {%s};" % (x0, bas))
        for n, (q, ad) in enumerate(AD_.items()):
            y = -0.36 * n
            C_.append(r"\node[anchor=west,inner sep=0] at (%.2f,%.2f) {%s};\fill[black!6] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (x0, y, ad, x0 + sol, y - 0.14, x0 + sol + en, y + 0.14))
            for dl, r, dy in (("en", "urun", 0.07), ("tr", "urun!45", -0.07)):
                o = tek(R, q, dl, kos)
                if o > 0:
                    C_.append(r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (r, x0 + sol, y + dy - 0.065, x0 + sol + en * o, y + dy + 0.065))
            C_.append(r"\node[anchor=west,inner sep=1.5pt,text=black!65] at (%.3f,%.2f) {%s/%s};" % (x0 + sol + en, y, v(100 * tek(R, q, "en", kos), 0), v(100 * tek(R, q, "tr", kos), 0)))
    C_.append(r"\fill[urun] (6.1,-2.42) rectangle (6.35,-2.30);\node[anchor=west,inner sep=2pt] at (6.37,-2.36) {İngilizce cümle};\fill[urun!45] (6.1,-2.76) rectangle (6.35,-2.64);\node[anchor=west,inner sep=2pt] at (6.37,-2.70) {Türkçe cümle};")
    with open(os.path.join(BU, "sekil", "kavram.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(C_ + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi kavram.tex")


def yol(R, Y, O, S):
    """Tablo: bilginin karara ulastigi yollar yan yana"""
    T_, K, g = oku("temiz.json"), oku("kavram_video.json"), oku("gomme_video.json")["MiniLM-L6/en"]["shanghaitech"]
    s, D = K["video"]["shanghaitech"], [r for q, r in K["sonradan"]["tur"].items() if q.split("/")[1] not in ("bicycle", "car", "motorcycle", "skateboarding")]
    yk = lambda k: "%s (%d olay)" % (v(T_[k]["ortalama"][0]), round(sum(T_[k]["kume"][a][1] * n for a, n in (("ucsd", 52), ("behave", 9), ("caviar", 20)))))  # noqa: E731
    cu = lambda x: "%d olay; %s dk/saat" % (x["yakalanan"], v(x["olaysiz_dk_saat"], 1))  # noqa: E731
    nd = {k: sum(r[k] for r in D) for k in ("olay", "cumleyle", "kuralla")}
    L = [("Bilginin kaynağı", "elle verilen sınırlar", "bulut modeli, kurulumda bir kez", "9 milyar parametre, kartta", "22 milyon parametre", "700 parametre, benzetim"),
         (r"Bilinen türler, yeni sahalar: $F_1$ (81 olay)", yk("R0"), yk("Ce"), yk("S30e"), "--", r"\textbf{%s}" % yk("Msde")),
         (r"Tek cümleyle eklenen nesne türü: 99 olay, yanlış uyarı", "--", cu(s["yeniden_yazilan_kural"]) + r"\textsuperscript{a}", cu(s["cumle_en"]), cu(g), "--"),
         ("Nesne olmayan tür: %d olay, doğru türle" % nd["olay"], "--", "%d olay\\textsuperscript{b}" % nd["kuralla"], "%d olay" % nd["cumleyle"], "bağlayacağı nesne yok", "--"),
         ("Kareden karara, kartta", v(R["kural"][0], 0) + " ms", v(Y["kural"][0], 0) + " ms", v(O["karar"][0], 0) + " ms", "ölçülmedi", "ölçülmedi"),
         ("GPU yükü, algılayıcı dahil", r"\%" + v(R["gpu"], 0), r"\%" + v(Y["gpu"], 0), r"\%" + v(O["gpu"], 0), "ölçülmedi", "ölçülmedi"),
         ("Yeni tür için gereken", "elle kural ve ayar", "bulut modeline yeniden başvuru", "tek cümle; kartta %s~s" % v(S["hazir_ms"][0] / 1000, 1), "tek cümle; yalnız nesne", "benzetimde tanım, yeniden eğitim")]
    not_ = r"\multicolumn{6}{@{}p{17.4cm}@{}}{\scriptsize\rule{0pt}{8pt}Yanlış uyarı: olaysız kayıtta uyarıda geçen süre. \textsuperscript{a}Aynı cümle yeniden bulut modeline verildiğinde. \textsuperscript{b}Kurallar baştan yazılmış hâliyle; bu 84 olayın 27'si kavga ve fırlatmadır, ikisinde de tanıma çok zayıftır.}"
    yaz("yol.tex", "\n".join(" & ".join(x) + r"\\" + (r"\addlinespace[2.5pt]" if i < len(L) - 1 else "") for i, x in enumerate(L)) + "\n\\bottomrule\n" + not_ + "\n")


def basamak():
    """Sekil: karari hizlandiran adimlar (sonuclar/c29_basamak)"""
    d = [json.load(open(os.path.join(BU, "..", "sonuclar", "c29_basamak", "yari%d.json" % y), encoding="utf-8")) for y in (0, 1)]
    m = lambda y, s, o: d[y]["olcum"]["%s/onek %s" % (s, o)]["ortanca_ms"] / 1000  # noqa: E731
    B = [("En yalın kurulum", m(0, "on_bir", "her kararda"), 0), ("+ sabit istem bellekte", m(0, "on_bir", "bellekte"), 0), ("+ tek soru", m(0, "tek", "bellekte"), 0), ("+ FP16 ağırlık", m(1, "tek", "bellekte"), 0), ("Aynısı, metin yazarak", m(1, "tek", "bellekte"), 100 / 13.8)]
    sol, k = 3.05, 4.75 / (B[-1][1] + B[-1][2])
    L, y = [r"\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize]"], 0.0
    for n, (ad, a, b) in enumerate(B):
        y = -0.43 * n - (0.12 if n == 4 else 0)
        r = "urun" if n == 3 else "urun!45" if n < 3 else "urun"
        L.append(r"\node[anchor=west,inner sep=0] at (0,%.3f) {%s};\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (y, r"\textbf{%s}" % ad if n == 3 else ad, r, sol, y - 0.14, sol + a * k, y + 0.14))
        if b:
            L.append(r"\fill[black!25] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (sol + a * k + 0.02, y - 0.14, sol + (a + b) * k, y + 0.14))
        L.append(r"\node[anchor=west,inner sep=2.5pt] at (%.3f,%.3f) {%s};" % (sol + (a + b) * k, y, (r"\textbf{%s s}" if n == 3 else "%s s") % v(a + b, 2)))
    with open(os.path.join(BU, "sekil", "basamak.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(L + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi basamak.tex", [round(b[1], 2) for b in B], "kat", round(B[0][1] / B[3][1], 2))
    return d


def canli_sekil():
    """Sekil 1: kartta calisirken eklenen cumle (sekil/canli_kare.py'nin kareleri ve zaman seridi)"""
    d = oku("c29_gosterim.json")
    s0, en = 1.72, 7.1
    X = lambda s: s0 + en * s / d["sure"]  # noqa: E731
    L = [r"\providecommand{\kck}{\fontsize{6.8}{7.8}\selectfont}\begin{tikzpicture}[x=1cm,y=1cm,font=\kck,cip/.style={anchor=north west,inner xsep=2.5pt,inner ysep=1.8pt,rounded corners=1pt}]"]
    L.append(r"\node[inner sep=0,anchor=north west] at (0,0) {\includegraphics[width=4.36cm]{sekil/canli_1.jpg}};")
    L.append(r"\node[cip,fill=white,text=black!75] at (0.06,-0.06) {\textbf{%s s} · bisiklet · tür bilinmiyor, uyarı yok};" % v(d["kare_s"][0], 0))
    L.append(r"\node[anchor=north west,draw=urun,fill=urun!7,rounded corners=1.5pt,line width=.7pt,text width=4.06cm,minimum height=2.44cm,inner sep=4pt,align=left] at (4.5,0) {\textcolor{urun!85!black}{\textbf{%s s · görevli tek cümle ekler}}\\[2.5pt]"
             r"\fontsize{7.8}{9.4}\selectfont\itshape ``Yaya yolunda tekerlekli bir şey var; sürülmesi, itilmesi ya da park edilmesi fark etmez, bu yol yalnızca yayalar içindir.''\\[2.5pt]\kck\upshape Okuma %s s · ilk karar %s s};" % (v(d["eklendi"], 0), v(d["hazir"] - d["eklendi"], 1), v(d["ilk_karar"] - d["eklendi"], 1)))
    for n, (ad, p) in enumerate((("kaykay", 2), ("motosiklet", 3), ("araç", 4))):
        x = 2.98 * n
        L.append(r"\node[inner sep=0,anchor=north west] at (%.2f,-2.56) {\includegraphics[width=2.86cm]{sekil/canli_%d.jpg}};\node[cip,fill=urun,text=white] at (%.2f,-2.61) {\textbf{%s s · %s: uyarı}};" % (x, p, x + 0.05, v(d["kare_s"][p - 1], 0), ad))
    y = -4.62
    for ad, A, r in (("Tekerlekli olay", d["olay"], "black!70"), ("Uyarı", d["uyari"], "urun")):
        L.append(r"\node[anchor=west,inner sep=0] at (0,%.2f) {%s};\fill[black!6] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (y, ad, X(0), y - 0.09, X(d["sure"]), y + 0.09))
        L += [r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (r, X(a), y - 0.09, X(b), y + 0.09) for a, b in A]
        y -= 0.29
    y -= 0.42
    G = [g for g in d["gpu"] if 0 <= g[0] <= d["sure"]]
    ort = [(G[i][0], sum(g[1] for g in G[max(i - 2, 0):i + 3]) / len(G[max(i - 2, 0):i + 3])) for i in range(len(G))]  # 5 ornekli kayan ortalama
    L.append(r"\node[anchor=west,inner sep=0,align=left] at (0,%.2f) {GPU yükü};\fill[urun!30] (%.3f,%.3f) %s -- (%.3f,%.3f) -- cycle;" % (y + 0.13, X(ort[0][0]), y, " ".join("-- (%.3f,%.3f)" % (X(a), y + 0.52 * b / 100) for a, b in ort), X(ort[-1][0]), y))
    L.append(r"\draw[black!45,line width=.4pt] (%.3f,%.3f) -- (%.3f,%.3f);\draw[black!25,line width=.3pt,densely dotted] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=east,inner sep=1.5pt,text=black!60] at (%.3f,%.3f) {\%%100};" % (X(0), y, X(d["sure"]), y, X(0), y + 0.52, X(d["sure"]), y + 0.52, X(0), y + 0.5))
    L.append(r"\draw[urun!85!black,line width=.8pt] (%.3f,-4.44) -- (%.3f,%.3f);\node[anchor=west,inner sep=2pt,text=urun!85!black] at (%.3f,-4.36) {\textbf{cümle eklenir}};" % (X(d["eklendi"]), X(d["eklendi"]), y, X(d["eklendi"])))
    L += [r"\node[anchor=north,inner sep=1.5pt,text=black!60] at (%.3f,%.3f) {%s};" % (X(s), y, "%d s" % s if s else "0") for s in range(0, 60, 10)]
    with open(os.path.join(BU, "sekil", "canli.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(L + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi canli.tex")


def gecikme(karar, yazma=100 / 13.8):
    """Sekil: ayni kartta uc karar bicimi. Yazma suresi olculen hizdan (13,8 belirtec/s) hesaplanir."""
    k = 5.3 / (karar + yazma)
    B = [("Sayısal kural", None, 0.04, 0, "0,04 s"), ("Karar modeli", "metin üretmez", karar, 0, v(karar, 2) + " s"), ("Aynı model, yazarak", "100 belirteçlik yanıt", karar, yazma, v(karar + yazma, 1) + " s")]
    L, y = [r"\providecommand{\kck}{\fontsize{6.8}{7.8}\selectfont}\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize]"], 0.0
    for n, (ad, alt, a, b, s) in enumerate(B):
        L.append(r"\node[anchor=west,inner sep=0,align=left] at (0,%.2f) {%s%s};" % (y, ad, r"\\[-1pt]{\kck\color{black!60}%s}" % alt if alt else ""))
        r = "black!55" if n == 0 else "urun"
        L.append(r"\fill[%s] (2.68,%.3f) rectangle (%.3f,%.3f);" % (r, y - 0.13, 2.68 + a * k, y + 0.13))
        if b:
            L.append(r"\fill[black!28] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (2.68 + a * k + 0.02, y - 0.13, 2.68 + (a + b) * k, y + 0.13))
            L.append(r"\node[inner sep=0,font=\kck] at (%.3f,%.3f) {yazma %s s};" % (2.68 + (a + b / 2) * k, y, v(b, 2)))
        L.append(r"\node[anchor=%s,inner sep=2pt] at (%.3f,%.3f) {%s};" % ("south east" if b else "west", 2.68 + (a + b) * k + (0.05 if not b else 0.07), y + (0.1 if b else 0), s))
        y -= 0.68
    with open(os.path.join(BU, "sekil", "gecikme.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(L + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi gecikme.tex")


def zaman():
    """Sekil: karttaki canli kosuda uyarida gecen anlar (F1 farki ortanca olan Avenue videosu; kod/devam_24aralik/zaman_seridi.py)"""
    d = oku("zaman_seridi.json")
    if d is None:
        return
    sol, en = 2.25, 6.3  # etiket sutunu ve eksen (cm)
    X = lambda s: sol + en * s / d["sure"]  # noqa: E731
    O = [(max(a - 0.5, 0), min(b + 2.0, d["sure"])) for a, b in d["olay"]]  # olayin payli araligi: olcutle ayni
    L = [r"\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize]"]
    sat = [("Gerçek olay", d["olay"], "black!70", None), ("Hazır kurallar", d["kol"]["R0"], "rakip", "rakip!38"), ("Önerilen sistem", d["kol"]["SC30"], "urun", "urun!38")]
    for n, (ad, A, koyu, acik) in enumerate(sat):
        y = -0.42 * n
        L.append(r"\node[anchor=west,inner sep=0] at (0,%.2f) {%s};\fill[black!5] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (y, ad, X(0), y - 0.13, X(d["sure"]), y + 0.13))
        for a, b in A:
            L.append(r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (acik or koyu, X(a), y - 0.13, X(b), y + 0.13))
            for p, q in O if acik else []:
                if min(b, q) > max(a, p):
                    L.append(r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);" % (koyu, X(max(a, p)), y - 0.13, X(min(b, q)), y + 0.13))
    y = -0.42 * 2 - 0.24
    for s in range(0, int(d["sure"]) + 1, 10):
        L.append(r"\draw[black!50,line width=.4pt] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=north,inner sep=2pt] at (%.3f,%.3f) {%s};" % (X(s), y, X(s), y - 0.06, X(s), y - 0.05, "%d s" % s if s else "0"))
    with open(os.path.join(BU, "sekil", "zaman.tex"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(L + [r"\end{tikzpicture}%"]) + "\n")
    print("yazildi zaman.tex", d["video"])


def olcek():
    """Calismanin olcegi: kayit, kare, 9B modelin karar sayisi, kayit defteri. Kararlar ham dosyalardan sayilir; kaydirilmis kopyalar ve canli kosular sayilmaz."""
    import glob
    import re
    S = os.path.join(BU, "..", "sonuclar")
    n = kare = 0
    for p in glob.glob(os.path.join(S, "dumps", "*", "*.jsonl")):
        if os.path.basename(os.path.dirname(p)) in [a + b for a in GEL + TEM for b in ("", "_normal")]:
            n, kare = n + 1, kare + sum(1 for _ in open(p, encoding="utf-8"))
    karar = dosya = 0
    for p in glob.glob(os.path.join(S, "**", "*.jsonl"), recursive=True):
        q = os.path.relpath(p, S).replace(os.sep, "/")
        if q.startswith(("dumps", "canli", "c29", "gunluk", "deneme")) or any(s in q.rsplit("/", 1)[-1] for s in ("ozet", "karma", "_Ms2", "_S4.jsonl")):
            continue
        k = sum(1 for l in open(p, encoding="utf-8") if '"lg"' in l)  # "p" algilayici dokumlerinde de var, "lg" yalniz karar kaydinda
        karar, dosya = karar + k, dosya + (k > 0)
    d = open(os.path.join(BU, "..", "kod", "ON_KAYIT.md"), encoding="utf-8").read()
    girdi = sum(1 for l in d.splitlines() if re.match(r"\W*\d{1,2} Aralık,? \d{1,2}[.:]\d{2}", l))  # gunu ve saati yazili girdiler
    bin_ = lambda x: format(x, ",").replace(",", ".")  # noqa: E731
    print("olcek: kayit", n, "kare", bin_(kare), "| 9B karar", bin_(karar), "dosya", dosya, "| defterde zaman damgali girdi", girdi)
    return n, kare, karar, girdi


def sayilar(girdi, n_, kare, karar, B, Y, O, S):
    """Metindeki degisken sayilar (kayit defteri, olay sayilari, kart olcumleri)"""
    import glob
    import re
    y = os.path.join(PC, "temiz.md")
    n = dict(re.findall(r"(\w+) \d+ klip, [\d.]+ dk, (\d+) olay", open(y, encoding="utf-8").readline()))
    top = 194 + 74 + sum(map(int, n.values()))
    bin_ = lambda x: format(x, ",").replace(",", ".")  # noqa: E731
    guc = "" if O["guc"] else "Kartın güç sensörleri yönetici yetkisi istediği için enerji tüketimi ölçülmemiştir."
    M = [("nDefter", girdi), ("nUcsd", n["ucsd"]), ("nBehave", n["behave"]), ("nCaviar", n["caviar"]), ("nYeni", sum(map(int, n.values()))), ("nOlay", top), ("nKayit", n_), ("nDakika", "256"), ("nKarar", bin_(karar)),
         ("belDort", v(B[0]["bellek_mb"] / 1024, 1)), ("belFp", v(B[1]["bellek_mb"] / 1024, 1)), ("cKural", v(Y["kural"][0], 0)), ("odKarar", v(O["karar"][0] / 1000, 2)), ("odSayi", O["n"]), ("odKural", v(O["kural"][0], 0)), ("odKuralY", v(O["kural"][1], 0)),
         ("nDeg", S["n"]), ("sHazir", v(S["hazir_ms"][0] / 1000, 1)), ("sIlk", v(S["ilk_karar_ms"][0] / 1000, 1)), ("gucSinir", guc),
         ("cumleTr", r"\textit{``yaya yolunda tekerlekli bir şey var; sürülmesi, itilmesi ya da park edilmesi fark etmez, bu yol yalnızca yayalar içindir''}")]
    with open(os.path.join(BU, "tablo", "sayilar.tex"), "w", encoding="utf-8", newline="\n") as f:
        for ad, x in M:
            f.write("\\newcommand{\\%s}{%s}\n" % (ad, x))
    print("yazildi sayilar.tex", {a: x for a, x in M if a not in ("cumleTr", "gucSinir")})


if __name__ == "__main__":
    import glob
    n_, kare_, karar_, girdi_ = olcek()
    S_ = json.load(open(os.path.join(BU, "..", "sonuclar", "c29_degisim", "ozet.json"), encoding="utf-8"))["degisim"]
    ana()
    orman()
    duyarlik()
    R_, Y_, O_ = xavier()
    cumle()
    dil()
    yol(R_, Y_, O_, S_)
    B_ = basamak()
    canli_sekil()
    sayilar(girdi_, n_, kare_, karar_, B_, Y_, O_, S_)
