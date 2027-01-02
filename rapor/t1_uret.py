# -*- coding: utf-8 -*-
"""Bulutsuz is bolumu raporunun tablolari, sekilleri, degiskenleri: butun sayilar sonuc dosyalarindan. python t1_uret.py"""
import json, os, re
import tablo_uret as TU
from tablo_uret import v, ar
BU = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(BU, "..", "deney_kural_bilen"); PC = TU.PC
J = lambda a, k=D: json.load(open(os.path.join(k, a), encoding="utf-8"))
def yaz(a, s): open(os.path.join(BU, "tablo_t1", a), "w", encoding="utf-8", newline="\n").write(s + "\n"); print("yazildi", a)
G, Y, I, E2 = J("t1_gelistirme.json"), J("t1_yeni.json"), J("dogrulama/sonuc.json"), J("dogrulama/ek2.json"); E3, KA = J("dogrulama/ek3.json"), J("dogrulama/kucuk_ag.json"); IK = I["kol"]; IK["Msde"] = dict(KA["tasinan"]["Msde"], auc=KA["auc"]); IK["HEP"]["olaysiz"] = 60.0; b = lambda s, e: r"\textbf{%s}" % s if e else s
# ana tablo
AD = [("R0", "R0", "Hazır kurallar"), ("R0A", "R0A", "Ayarlanan kurallar"), ("S30e", "S30e", "Karar modeli tek başına"), None, ("T0", "T0", r"\textbf{Kalibre kurallar (önerilen)}"), ("T1", "T1", "Nadirlik toplamı (kural + model)"), None, ("Ce", "Ce", r"Bulutun yazdığı kurallar\textsuperscript{a}"), ("Msde", "Msde", r"Küçük ağ (benzetimle)\textsuperscript{b}"), None, ("HEP", "HEP", "Hiç susmayan sistem (taban)")]
en = lambda f, L: max(f(x) for x in L); K = [a for a in AD if a]; eg, ey, ei = max(G[a[0]]["ortalama"][0] for a in K), max(Y[a[0]]["ortalama"][0] for a in K), max(IK[a[1]]["f1"][0] for a in K if a[1]); L = []
for a in AD:
    if a is None: L.append(r"\midrule"); continue
    g, y, i = G[a[0]], Y[a[0]], IK.get(a[1]) if a[1] else None
    h = [a[2], b(v(g["ortalama"][0]), g["ortalama"][0] == eg) + " " + ar(g["f1_aralik"]), b(v(y["ortalama"][0]), y["ortalama"][0] == ey) + " " + ar(y["f1_aralik"])]
    h += ["--"] * 4 if i is None else [b(v(i["f1"][0]), i["f1"][0] == ei) + " " + ar(i["f1"][1:]), "%d" % i["yakalanan"], "--" if i["olaysiz"] is None else v(i["olaysiz"], 1), v(i["auc"], 1)]
    L.append((r"\biz " if a[0] == "T0" else "") + " & ".join(h) + r"\\")
yaz("ana.tex", "\n".join(L) + "\n\\bottomrule\n" + r"\multicolumn{7}{@{}p{17.4cm}@{}}{\scriptsize\rule{0pt}{8pt}Zeminli: önerilen düzenin bilinen türlerdeki yolu. Kalın: sütundaki en yüksek $F_1$. Yak.: 153 olaydan yakalanan. Yan.: aynı kameranın 201,5 dakikalık olaysız eğitim kaydında uyarıda geçen süre, dk/saat. \textsuperscript{a}Kurulumda bulut modeli ister. \textsuperscript{b}Her sözleşme için benzetimle yeniden eğitilir; IITB-Corridor sonucu, etiketler açıldıktan sonra aynı tarifle eklenmiştir.}")
# esit yanlis uyari: yakalanan, F1, testin olaysiz bolumlerinde yanlis uyari
EY = [("R0", "Hazır kurallar"), ("T0", "Kalibre kurallar"), ("T1", "Nadirlik toplamı"), ("Ce", r"Bulutun yazdığı kurallar"), ("Msde", "Küçük ağ (benzetimle)")]; es = lambda s, k: KA[s]["Msde"] if k == "Msde" else E3["%s %s" % (s, k)]; f1 = lambda s, k: (lambda x: x[0] if isinstance(x, list) else x)(es(s, k)["f1"])
assert all(abs(E3["%s %s" % (s, k)]["f1"] - E2[s + " f1"][k]) < 1e-9 for s in ("10", "5") for k in ("R0", "T0", "T1", "Ce")) and all(abs(KA[s]["T0"]["f1"][0] - E3[s + " T0"]["f1"]) < 1e-9 for s in ("10", "5"))
en5 = {s: (max(es(s, k)["yakalanan"] for k, _ in EY), max(f1(s, k) for k, _ in EY)) for s in ("10", "5")}
yaz("esit.tex", "\n".join((r"\biz " if k == "T0" else "") + a + " & " + " & ".join(" & ".join([b("%d" % es(s, k)["yakalanan"], es(s, k)["yakalanan"] == en5[s][0]), b(v(f1(s, k)), f1(s, k) == en5[s][1]), v(es(s, k)["yanlis"], 1)]) for s in ("10", "5")) + r"\\" for k, a in EY) + "\n\\midrule\nHiç susmayan sistem\\textsuperscript{a} & 153 & " + v(E3["HEP"]["f1"]) + " & 60,0 & 153 & " + v(E3["HEP"]["f1"]) + " & 60,0" + r"\\" + "\n\\bottomrule")
# sinirlar
S = J("sinirlar.json"); o = lambda t: S[t]["oran"]; assert S["dancing"]["puan"] is None and max(o(t) for t in ("bicycle", "motorcycle", "skateboarding", "throwing")) < .001
sat = [("bisiklet, motosiklet", "güven 0,40, 5 kare", "algılanması yeter"), ("araba", "güven 0,40, 5 kare", "güven " + v(.4 * o("car"), 2) + ", 5 kare"), ("koşma", "2,0 boy/s, 5 kare", v(2 * o("running"), 1) + " boy/s"), ("oyalanma", "10 s", v(10 * o("loitering"), 1) + " s"), ("zıplama", "0,25 boy, 3 kare", v(.25 * o("jumping"), 2) + " boy"), ("düşme", r"boy/en kaybı \%45", r"boy/en kaybı \%" + v(45 * o("falling"), 0)), ("dans", "1,5 /s, 8 kare", "kapalı")]
yaz("sinir.tex", "\n".join(" & ".join(x) + r"\\" for x in sat) + "\n\\bottomrule")
# cumle
M, KV = J("m_duzeni.json"), J("kavram_video.json", PC)["video"]; C1 = J("cumle_t1.json")["C1"]
k = lambda a, s, u: " & ".join([a, str(s["yakalanan"]), v(s["f1"][0]), v(s["olaysiz_dk_saat"] if "olaysiz_dk_saat" in s else s["olaysiz"], 1), str(u["yakalanan"]), v(u["f1"][0]), v(u["olaysiz_dk_saat"] if "olaysiz_dk_saat" in u else u["olaysiz"], 1)]) + r"\\"
A, B = KV["shanghaitech"], KV["ucsd"]; GV = J("gomme_video.json", PC); GM = [k(a + r"\textsuperscript{†}", *[dict(GV[m][s], f1=GV[m][s]["f1"] if isinstance(GV[m][s]["f1"], list) else [GV[m][s]["f1"]]) for s in ("shanghaitech", "ucsd")]) for a, m in (("Küçük gömme modeli (İng.)", "MiniLM-L6/en"), ("Küçük gömme modeli (Tr.)", "E5-small/tr"))]; assert M["K1"]["tekerlekli"] == [A["cumle_en"]["yakalanan"], 99] and M["K1tr"]["tekerlekli"] == [A["cumle_tr"]["yakalanan"], 99]
yaz("cumle.tex", "\n".join([k(r"\biz Karar modeli (İng.), önerilen", A["cumle_en"], B["cumle_en"]), k(r"\biz Karar modeli (Tr.), önerilen", A["cumle_tr"], B["cumle_tr"]), k("Nadirlik toplamı (İng.)", C1["shanghaitech/K1"], C1["ucsd/K1"]), *GM, k("Bulut modeli kural yazar", A["yeniden_yazilan_kural"], B["yeniden_yazilan_kural"]), r"\bottomrule"]))
# orman: kalibre kurallarin farklari
x0, x1, ens, sol = -.15, .2, 2.9, 2.95; X = lambda f: sol + (min(max(f, x0), x1) - x0) / (x1 - x0) * ens; Lg, go, y = [r"\begin{tikzpicture}[x=1cm,y=1cm,font=\scriptsize]"], [], 0.
for bas, L_ in (("Geliştirme kümeleri", [("Ayarlanan kurallar", G["T0-R0A"]["ortalama"]), ("Bulutun yazdığı kurallar", G["T0-Ce"]["ortalama"])]), ("Üç yeni saha", [("Ayarlanan kurallar", Y["T0-R0A"]["ortalama"]), ("Bulutun yazdığı kurallar", Y["T0-Ce"]["ortalama"])]),
                ("IITB-Corridor, taşınan eşik", [("Ayarlanan kurallar", I["fark"]["T0-R0A"])]), ("IITB-Corridor, 10 dk/saatte eşitlenmiş", [("Hazır kurallar", E2["10 T0-R0"]), ("Nadirlik toplamı", E2["10 T0-T1"]), ("Bulutun yazdığı kurallar", E2["10 T0-Ce"]), ("Küçük ağ", KA["10 T0-Msde"]), ("Hiç susmayan sistem", E3["10 T0"]["taban"])]), ("IITB-Corridor, 5 dk/saatte eşitlenmiş", [("Hazır kurallar", E2["5 T0-R0"]), ("Nadirlik toplamı", E2["5 T0-T1"]), ("Bulutun yazdığı kurallar", E2["5 T0-Ce"]), ("Küçük ağ", KA["5 T0-Msde"]), ("Hiç susmayan sistem", E3["5 T0"]["taban"])])):
    go.append(r"\node[anchor=west,inner sep=0,font=\scriptsize\itshape] at (0,%.3f) {%s};" % (y, bas)); y -= .35
    for a, (f, lo, hi) in L_:
        r = "urun" if lo > 0 else "rakip" if hi < 0 else "black!55"
        go += [r"\node[anchor=west,inner sep=0] at (0.1,%.3f) {%s};" % (y, a), r"\draw[%s,line width=1pt] (%.3f,%.3f) -- (%.3f,%.3f);\fill[%s] (%.3f,%.3f) circle[radius=1.8pt];" % (r, X(lo), y, X(hi), y, r, X(f), y), r"\node[anchor=west,inner sep=0] at (%.3f,%.3f) {%s};" % (sol + ens + .08, y, v(f, isaret=True) + " " + ar((lo, hi), 3, True))]; y -= .35
    y -= .08
alt = y + .08 + .35 - .24
for f in (-.1, 0, .1, .2): Lg.append(r"\draw[%s] (%.3f,0.1) -- (%.3f,%.3f);\node[anchor=north,inner sep=2pt] at (%.3f,%.3f) {%s};" % ("black!70,line width=.5pt" if f == 0 else "black!15,line width=.4pt", X(f), X(f), alt, X(f), alt, v(f, 1, True) if f else "0"))
Lg.append(r"\node[anchor=north,inner sep=0] at (%.3f,%.3f) {kalibre kuralların $F_1$ farkı};" % (sol + ens / 2, alt - .34)); yaz("orman.tex", "\n".join(Lg + go + [r"\end{tikzpicture}%"]))
# kart
if os.path.exists(os.path.join(D, "kart", "ozet.json")) and "uzun" in J("kart/ozet.json"):
    Q = J("kart/ozet.json"); u, e, z = Q["uyku"], Q["ekle"], Q["uzun"]; ms = lambda x: "--" if not x else v(x[0], 0) + " / " + v(x[1], 0) + " ms"
    R = [("Kareden kurala\\textsuperscript{a}", ms(u["kural_ms"]), ms(z["kural_ms"])), ("Kareden modelin kararına\\textsuperscript{a}", "--", ms(z["model_ms"])), ("GPU yükü (ortanca)", r"\%" + v(u["gpu"], 0), r"\%" + v(z["gpu"], 0)), ("İşlemci yükü (ortanca)", r"\%" + v(u["cpu"], 0), r"\%" + v(z["cpu"], 0)), ("Bellek artışı", v(u["bellek_gib"], 1) + " GiB", v(z["bellek_gib"], 1) + " GiB"), ("En yüksek sıcaklık", v(u["isi"], 0) + " °C", v(z["isi"], 0) + " °C"), ("Süre", v(u["dk"], 1) + " dk", v(z["dk"], 1) + " dk"), ("Model kararı", "0", "{:,}".format(z["karar"]).replace(",", ".")), ("Kayıp kare", str(u["kayip_kare"]), str(z["kayip_kare"]))]
    yaz("kart.tex", "\n".join(" & ".join(x) + r"\\" for x in R) + "\n\\bottomrule")
    yaz("say.tex", "\n".join(r"\newcommand{\%s}{%s}" % x for x in (("uzunDk", v(z["dk"], 0)), ("uzunKarar", "{:,}".format(z["karar"]).replace(",", ".")), ("uzunIkiSn", str(z["2s_asan"])), ("uzunIsi", v(z["isi"], 0)), ("cumleN", str(e["cumle"]["n"])), ("cumleHazir", v(e["cumle"]["hazir_ms"][0] / 1000, 1)), ("cumleIlk", v(e["cumle"]["ilk_karar_ms"][0] / 1000, 1)), ("uykuGpu", v(u["gpu"], 0)), ("uykuMs", v(u["kural_ms"][0], 0)))))
