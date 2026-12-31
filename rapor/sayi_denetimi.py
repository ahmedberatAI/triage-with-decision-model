# -*- coding: utf-8 -*-
"""Raporun metnindeki sayilarin denetimi: her sayi sonuc dosyalarindan yeniden hesaplanir ve metinde gecip gecmedigine bakilir.
  python -X utf8 sayi_denetimi.py          -> uymayan satirlar; sonunda toplam"""
import json
import math
import os
import re

import tablo_uret as TU

BU = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BU, "..", "sonuclar")
KOD = os.path.join(BU, "..", "kod")


def duz(t):
    """LaTeX isaretlerinden arindirilmis metin"""
    t = re.sub(r"(?<!\\)%.*", "", t)
    for a, b in ((r"\%", "%"), ("{,}", ","), (r"\,", ""), (r"\;", " "), ("~", " "), ("$", ""), (r"\textbf{", ""), (r"\times", "x"), (r"\cdot", "·"), (r"\le", "<="), (r"\ge", ">=")):
        t = t.replace(a, b)
    for a, b in re.findall(r"\\newcommand\{(\\n\w+)\}\{(\w+)\}", open(os.path.join(BU, "tablo", "sayilar.tex"), encoding="utf-8").read()):
        t = re.sub(re.escape(a) + r"(\{\})?(?![A-Za-z])", b, t)
    return re.sub(r"\s+", " ", t).replace("; ", ";").replace("{", "").replace("}", "")


metin = duz(" ".join(open(os.path.join(BU, f + ".tex"), encoding="utf-8").read() for f in ("ozet", "govde1", "govde2", "govde3")))
kotu, n, kapsam = [], 0, []


def v(x, k=3, isaret=False):
    s = ("%+.*f" if isaret else "%.*f") % (k, x + (1e-9 if x > 0 else -1e-9))  # yarim yukari: 15,35 -> 15,4
    return s.replace(".", ",")


def bak(ad, *parca):
    """parca: metinde aynen gecmesi gereken dizgiler; gectikleri yerler kapsam listesine girer"""
    global n
    for p in parca:
        p = p.replace("; ", ";").replace("{", "").replace("}", "")
        n += 1
        y = [m.start() for m in re.finditer(re.escape(p), metin)]
        if not y:
            kotu.append("%-34s metinde yok: %s" % (ad, p))
        kapsam.extend((s, s + len(p)) for s in y)


def ar(x, k=3):
    return "[%s; %s]" % (v(x[0], k, True), v(x[1], k, True))


def js(ad, kok=os.path.join(S, "pc")):
    return json.load(open(os.path.join(kok, ad), encoding="utf-8"))


G, GE, T, TE, U, E, ET = (js(x + ".json") for x in ("gelistirme", "gelistirme_ek", "temiz", "temiz_ek", "temiz_ucsd", "ek_sayilar", "ek_sayilar_temiz"))
B, BT, BE, KV, GV, KM, GD = (js(x + ".json") for x in ("butce_duyarlik", "butce_temiz", "butce_ek", "kavram_video", "gomme_video", "kavram_metin", "gunluk_dil"))
kayit = open(os.path.join(KOD, "ON_KAYIT.md"), encoding="utf-8").read()
f1 = lambda D, k: v(D[k]["ortalama"][0])  # noqa: E731
kf = lambda D, k, a: v(D[k]["kume"][a][0])  # noqa: E731
p3 = lambda x: v(x, 3, True)  # noqa: E731
o = lambda D, c: D[c]["ortalama"]  # noqa: E731
BS = [js("yari%d.json" % y, os.path.join(S, "c29_basamak")) for y in (0, 1)]
ilk, son = BS[0]["olcum"]["on_bir/onek her kararda"]["ortanca_ms"] / 1000, BS[1]["olcum"]["tek/onek bellekte"]["ortanca_ms"] / 1000
s99, u52 = KV["video"]["shanghaitech"], KV["video"]["ucsd"]
# --- ozet
bak("ozet", "%s saniyeden %s saniyeye, algılayıcıyla birlikte 1,0 saniyeye" % (v(ilk, 1), v(son, 1)), "%d tekerlekli araç olayının %d'ini, Türkçe yazıldığında %d'unu" % (s99["cumle_en"]["olay"], s99["cumle_en"]["yakalanan"], s99["cumle_tr"]["yakalanan"]), "olaysız kayıtta saatte %s dakika yanlış uyarı" % v(s99["cumle_en"]["olaysiz_dk_saat"], 1), "altı durumdan üçü tanınmamıştır", "22 milyon parametreli bir model daha yüksek", "9 milyar parametreli bir karar modeli")
assert GV["MiniLM-L6/en"]["shanghaitech"]["f1"] > s99["cumle_en"]["f1"][0] and GV["MiniLM-L6/en"]["ucsd"]["f1"] > KV["video"]["ucsd"]["cumle_en"]["f1"][0]
# --- I
assert "54,6 dk/saat boş uyarısının 54,5'i \"dancing\"" in kayit
bak("giris", "her saatin 54,5 dakikasını", "saniyede 13,8 belirteç (token) yazar", "yüz belirteçlik bir açıklama %s saniye sürer" % v(100 / 13.8, 1), "%s saniyeden %s saniyeye indiren üç adım" % (v(ilk, 1), v(son, 1)), "algılayıcıyla birlikte süre 1,0 saniyedir", "9 milyar parametreli bir model saniyede", "bir saniyede 9 milyar", "olay başından 5 s sonra")
assert "metin yazma 13,8 belirteç/s" in kayit
# --- II
def calisma_notu(ad, *aranan):
    """Calisma notundaki dayanak; notlar acik depoda bulunmaz, o zaman yalnizca bu kontrol atlanir."""
    y = os.path.join(BU, "..", "notlar", ad)
    if not os.path.exists(y):
        return print("atlandi (calisma notu yok):", ", ".join(aranan))
    t = open(y, encoding="utf-8").read()
    for p in aranan:
        assert p in t, p


calisma_notu("claude_sohbet_aktarimi.md", "187", "%51,9", "%4,3")
bak("yayin sayimi", "2025--2026 tarihli 187 yayın", "%51,9'unun tek bir derin ağ", "%4,3'ünün")
# --- III
ES = json.load(open(os.path.join(KOD, "kurallar", "son_esikler.json"), encoding="utf-8"))
bak("sistem", "33 ölçüm hesaplanır", "sağlanan kural 0,5'in üstünde", "yazılan kurallar %s, karar modeli %s, birleşim %s" % (v(ES["C"], 2), v(ES["S30"], 2), v(ES["SC30"], 2)), "1,5 saniyede bir karar verir", "Saatte 10 dakika, yöntemleri", "<= 10", "OpenChoice v2 Compact 9B")
# --- IV
kat = ilk / son
assert 6.9 < kat < 7.6, kat
calisma_notu("durum.md", "32 katman, 24'ü doğrusal dikkat")
assert "karttaki" in kayit
sat = sum(1 for _ in open(os.path.join(KOD, "motor", "karar_motoru.cpp"), encoding="utf-8"))
assert 210 <= sat <= 230, sat
bak("kart", "bir karar %s s sürer" % v(ilk, 2), "yedide birine indirir", "(ShanghaiTech'te %d belirteç)" % BS[0]["onek_tok"], "32 katmanından 24'ü", "6,4 GB'lık 4 bitlik", "yaklaşık 220 satırlık", "4.292 ortak pencerenin %99,1'inde", "On bir evet-hayır sorusu", "aynı 20 gerçek özet", "saniyede 13,8 belirteç)", "32 GB'lık kartta", "%s Saniyeden %s Saniyeye İndirmek" % (v(ilk, 1), v(son, 1)))
assert BS[0]["olcum"]["tek/onek bellekte"]["n"] == 20 and "4.292" in kayit or "4292" in kayit
X9 = js("c29_f1.json")["shanghaitech"]
assert X9["kol"]["is_bolumu"]["yakalanan"] == X9["olay"] == 27 and X9["tekerlekli"] == [11, 11] and len(X9["video"]) == 12
DG = js("ozet.json", os.path.join(S, "c29_degisim"))
assert DG["degisim"]["n"] == 21 and DG["degisim"]["ilk_kararli"] == 15 and DG["hata"] == []
bak("kart canli", "16 farklı cümle", "(15 ölçüm;", "12 videodaki 11 tekerlekli olayın tümünü, iş bölümü 27 olayın tümünü", "95. yüzdelikte %s s'dir (yalnız yazılan kurallarda %s s)" % (v(js("c29_gecikme.json")["is_bolumu"]["p95_s"], 1), v(js("c29_gecikme.json")["yazilan"]["p95_s"], 1)), "ortanca 34 ms'den", "95. yüzdelikte 43 ms'den", "birkaç kez erişilemez olmuş", "en çok %s s gerisine düşer" % v(DG["kareden_kural_kararina_ms"][2] / 1000, 1), "beş tekerlekli tür", "hiçbiri 2 saniyeyi aşmamıştır")
# --- V veri tablosu
import glob  # noqa: E402

FPS = {"shanghaitech": 24.0, "avenue": 25.0, "ucsd": 10.0, "behave": 25.0, "caviar": 25.0}
AD = {"shanghaitech": "ShanghaiTech", "avenue": "CUHK Avenue", "ucsd": "UCSD Ped1, Ped2", "behave": "BEHAVE", "caviar": "CAVIAR"}
top = [0, 0.0, 0.0, 0]
for d in FPS:
    ss = lambda k: [sum(1 for _ in open(p, encoding="utf-8")) for p in glob.glob(os.path.join(S, "dumps", k, "*.jsonl"))]  # noqa: E731
    K, N, olay = ss(d), ss(d + "_normal"), (E if d in E else ET)[d]["olay"]
    top = [top[0] + len(K), top[1] + sum(K) / FPS[d] / 60, top[2] + sum(N) / FPS[d] / 60, top[3] + olay]
    bak("veri tablosu " + d, "%s & %s & %d & %s dk%s & %d & %s" % (AD[d], "Geliştirme" if d in TU.GEL else "Dokunulmamış", len(K), v(sum(K) / FPS[d] / 60, 1), "\\textsuperscripta" if d == "behave" else "", olay, "yok" if not N else "%s dk" % v(sum(N) / FPS[d] / 60, 1)))
bak("veri tablosu toplam", "Toplam & & %d & %s dk & %d & %s dk" % (top[0], v(top[1], 1), top[3], v(top[2], 1)))
assert abs(top[1] + top[2] - 256) < 0.6, top  # \\nDakika
assert "49 dakikanın 35,0'ı etiketsiz" in kayit and "Avenue 87,2 (yayımlanan 85,1), ShanghaiTech 73,0 (yayımlanan 72,8)" in kayit
bak("duzen", "35,0 dakikası etiketsizdir", "ShanghaiTech'te 73,0 (yayımlanan 72,8), Avenue'da 87,2 (yayımlanan 85,1)", "k=5 en yakın", "yaklaşık 700 parametreli", "saatte 10 dakikadan çok uyarı veren", "hiç susmayan bir sistem geliştirme kümelerinde %s, dokunulmamış kümelerde %s alır" % (f1(G, "HEP"), f1(T, "HEP")),
    "0,5 s öncesi ile bitişinden 2 s sonrası", "%95 güven aralığıdır", "1,1 s gecikmeyle", "438 dosyanın", "16 yerine 20 olay")
assert sum(1 for _ in open(os.path.join(KOD, "kurallar", "dondurma_ozetleri.txt"), encoding="utf-8")) == 438
# --- VI-A
e, t_, b5 = s99["cumle_en"], s99["cumle_tr"], s99["bes_madde"]
SN = js("kavram_video.json")["sonradan"]
W = SN["toplam"]
bak("VI-A video", "gerçekten geçen %d bisiklet" % e["olay"], "İngilizce cümleyle %d, Türkçe cümleyle %d olayı yakalar" % (e["yakalanan"], t_["yakalanan"]), "yazıldığında sayı %d'dir" % b5["yakalanan"], "saatte %s dakikadan %s dakikaya çıkar" % (v(b5["olaysiz_dk_saat"], 1), v(e["olaysiz_dk_saat"], 1)), "%s'den %s'ya iner" % (v(b5["f1"][0]).replace("0,842", "0,842"), v(e["f1"][0])), "(%s'a %s)" % (v(GV["MiniLM-L6/en"]["shanghaitech"]["f1"]), v(e["f1"][0])),
    "%d olayın %d'ini yakalar" % (u52["cumle_en"]["olay"], u52["cumle_en"]["yakalanan"]), "22 milyon parametreli bir gömme modeli", "seçerek %d olay yakalar" % GV["MiniLM-L6/en"]["shanghaitech"]["yakalanan"], "sayıyı, %d olayı verir" % s99["yeniden_yazilan_kural"]["yakalanan"])
assert e["yakalanan"] >= 0.8 * b5["yakalanan"] and GV["MiniLM-L6/en"]["shanghaitech"]["olaysiz_dk_saat"] < e["olaysiz_dk_saat"]
gr = lambda T_, k: sum(SN["tur"][x][k] for x in T_)  # noqa: E731
NT = ["shanghaitech/" + x for x in ("bicycle", "car", "motorcycle", "skateboarding")]
KS, KF = ["shanghaitech/running", "avenue/running"], ["shanghaitech/fighting", "shanghaitech/throwing", "avenue/throwing"]
assert len(SN["tur"]) == 12
bak("VI-A sonradan", "12 türün her biri", "tür bilinmezken %s, cümleyle eklenince %s, kuralı baştan yazılmışken %s'dir" % tuple(v(W["f1_ort"][k]) for k in ("tur_bilinmiyor", "cumleyle_eklendi", "kural_yazildi")), "(%s, %s)" % (p3(W["cumleyle_eksi_bilinmiyor"][0]), ar(W["cumleyle_eksi_bilinmiyor"][1:])),
    "(%d olayda %d ve %d)" % (gr(NT, "olay"), gr(NT, "cumleyle"), gr(NT, "kuralla")), "(%d olayda cümle %d, kural %d)" % (gr(KS, "olay"), gr(KS, "cumleyle"), gr(KS, "kuralla")), "(%d olayda %d ve %d)" % (gr(KF, "olay"), gr(KF, "cumleyle"), gr(KF, "kuralla")), "%d olayın cümleyle %d'sı, baştan yazılmış kuralla %d'i" % tuple(gr([x for x in SN["tur"] if x not in NT], q) for q in ("olay", "cumleyle", "kuralla")), "en az beş olayı olan 12")
assert gr(KF, "cumleyle") == 0 and W["cumleyle_eksi_bilinmiyor"][1] > 0 > W["cumleyle_eksi_kural"][1] and W["cumleyle_eksi_kural"][2] > 0


def say(R, dil, kos, iste, ad=None, esik=0.6):
    u = m_ = 0
    for q, d in R["kosul"].items():
        a, l, c = q.split("/")
        if l == dil and c == kos and (ad is None or a in ad):
            y = [(1 - p[0] >= esik) and max(range(1, len(p)), key=p.__getitem__) - 1 == d["sira"] for p in d["p"]]
            u, m_ = u + sum(y if iste else [not x for x in y]), m_ + len(y)
    return u, m_


IY, KO = ("acele", "yerde", "yalniz"), ("kalabalik", "oyalanan", "yakin")
bak("VI-A dil", "nesnelerin %d'de %d'ini" % say(KM, "en", "uye", 1)[::-1], "ilgisiz nesnelerin %d'sinde susar" % say(KM, "en", "ilgisiz", 0)[0], "Türkçe olduğunda %d'te kalır" % say(KM, "tr", "uye", 1)[0], "%80 sınırını geçemez", "(%d'da %d;Türkçede %d)" % (*say(GD, "en", "var", 1, IY)[::-1], say(GD, "tr", "var", 1, IY)[0]), "(%d'de %d)" % say(GD, "en", "var", 1, KO)[::-1])
assert say(KM, "tr", "uye", 1, ("yiyecek",))[0] == 0 and say(KM, "tr", "uye", 1, ("mobilya",))[0] <= 12 and say(KM, "tr", "uye", 1)[0] < 256 <= say(KM, "en", "uye", 1)[0]
# --- VI-B
R = o(G, "SC30e-R0A"), o(T, "SC30e-R0A")
yk = lambda k: round(sum(T[k]["kume"][a][1] * m_ for a, m_ in (("ucsd", 52), ("behave", 9), ("caviar", 20))))  # noqa: E731
C0 = BE["yeni"]["10"]
FR = [BT["saha"]["10"][k]["f1_ort"] for k in ("C", "R0")]
bak("VI-B", "üstündür (%s;Tablo" % p3(R[0][0]), "fark %s'a iner" % p3(R[1][0]), "yazılan kurallar %s alır ve 81 olayın %d'sını" % (f1(T, "Ce"), yk("Ce")), "hazır kurallar %d'sini, birleşim %d'unu" % (yk("R0"), yk("SC30e")), "saatte 10 dakikanın altında", "taşınan 0,39 eşiğine bağlıdır", "Kendi 0,5 sınırlarıyla yazılan kurallar %s alır ve hazır kuralların (%s) gerisinde kalır" % (f1(T, "C"), f1(T, "R0")),
    "seçilirse %s'a iner" % p3(FR[0] - FR[1]), "([-0,005; +0,071])", "küçük ağ almıştır (%s)" % f1(T, "Msde"), "tek sınıf yöntemi %s, yazılan kurallar hiçbir kayıt almadan %s alır" % (kf(U, "NKe", "ucsd"), kf(T, "Ce", "ucsd")))
assert R[1][1] < 0 < R[1][2] and "**+0,030 [-0,005, +0,071]**" in kayit and max(T[k]["ortalama"][0] for k in T if isinstance(T[k], dict) and "f1_aralik" in T[k]) == T["Msde"]["ortalama"][0]
# --- VI-C
D1, D2 = o(G, "SC30e-Ce"), o(T, "SC30e-Ce")
_b5 = lambda g, k: v(json.load(open(os.path.join(S, "pc", "butce_%s.json" % {"gelistirme": "duyarlik"}.get(g, g)), encoding="utf-8"))["tasinan"]["5"][k]["f1_ort"], 2)  # noqa: E731
_b10 = json.load(open(os.path.join(S, "pc", "butce_temiz.json"), encoding="utf-8"))["tasinan"]["10"]
assert v(_b10["C"]["f1_ort"] - _b10["R0A"]["f1_ort"]) == "0,082"
bak("VI-C", "(%s'ye karşı %s;%s'a karşı %s)" % (f1(G, "Ce"), f1(G, "S30e"), f1(T, "Ce"), f1(T, "S30e")), "geliştirme kümelerinde %s, dokunulmamış kümelerde %s'dir" % (p3(D1[0]), p3(D2[0])), "olay %d'dan %d'a inmiştir" % (yk("Ce"), yk("SC30e")), "karar modeli de yazılan kuralların önüne geçer (%s'ya %s ve %s'ye %s)" % (_b5("gelistirme", "S30"), _b5("gelistirme", "C"), _b5("temiz", "S30"), _b5("temiz", "C")), "ortak eşikle +0,082 olan fark", "Sınır saatte 5 dakikaya ya da daha aza indiğinde", "saatte 2 ve 1 dakikada yazılan kurallar yine geridedir")
for D_ in (B["saha"]["2"], js("butce1_duyarlik.json")["saha"]["1"], BT["saha"]["2"], js("butce1_temiz.json")["saha"]["1"]):
    assert D_["C"]["f1_ort"] < D_["R0A"]["f1_ort"]
assert D1[1] < 0 < D1[2] and D2[1] < 0 < D2[2]
for D, D1_ in ((B, js("butce1_duyarlik.json")), (BT, js("butce1_temiz.json"))):
    for q in ("5", "2", "1"):
        D_ = D1_ if q == "1" else D
        assert D_["tasinan"][q]["C"]["f1_ort"] < D_["tasinan"][q]["R0A"]["f1_ort"], q
for g_ in ("gelistirme", "yeni"):
    assert BE[g_]["2"]["SC30-C"]["ortalama"][1] > 0
# --- VII
O = TU.canli("od", ("shanghaitech",), "c29_%s_%s")
Y = TU.canli("kural", klasor="c29_%s_%s")
assert v(O["karar"][0] / 1000, 1) == "1,0" and 26 < O["karar"][0] / Y["kural"][0] < 36, O["karar"][0] / Y["kural"][0]
A = lambda k: tuple(v(G[k]["auc"][d], 1) for d in TU.GEL)  # noqa: E731
rk = open(os.path.join(BU, "..", "notlar", "rakip_karsilastirma.md"), encoding="utf-8").read()
for p in ("| 86,7 | 94,3 |", "| 79,7 | 87,3 |", "| 85,9 | 93,7 (dergi sürümü", "92,2 → 62,9", "73,7 → 51,7"):
    assert p in rk, p
bak("VII", "30 kat hızlıdır", "Yazılan kurallar ShanghaiTech'te %s, Avenue'da %s, karar modeli tek başına %s ve %s, karar modelini içeren birleşim %s ve %s alır" % (*A("Ce"), *A("S30e"), *A("SC30e")), "Kare tahmini 72,8 ve 85,1", "nesne öznitelikleri 85,9 ve 93,7", "MULDE 86,7 ve 94,3", "73,7--92,2 aralığından 51,7--62,9", "AnyAnomaly 79,7 ve 87,3", "(Opus 5.6 ve 9B)", "Kesintisiz uzun çalışma gösterilmemiştir")
assert G["Ce"]["auc"]["shanghaitech"] > 79.7 and G["Ce"]["auc"]["avenue"] < 87.3 and G["S30e"]["kume"]["shanghaitech"][0] < G["R0"]["kume"]["shanghaitech"][0]
for h in ("+0,066 [+0,007; +0,122]", "−0,046 [−0,113; +0,021]", "−0,053 [−0,191; +0,111]"):
    assert h in kayit, h
    bak("hipotez", h.replace("−", "-"))
for p in ("çanta yasağı 32/60", "1,2 m/s sınırı 2/52"):
    assert p in kayit, p
assert O["asan"] == 0
sn = lambda x: v(x / 1000, 2)  # noqa: E731
bak("hipotez", "çanta yasağında 32/60, hız sınırında 2/52", "%s s;en uzunu %s s" % (sn(O["karar"][1]), sn(O["karar"][2])), "0,05 gerisinde", "33 videoda sağlanmadı", "107 videoda ilk koşul", "0,5 eşiğiyle", "kararların %80'i", "2 s'nin altındadır", "95. yüzdeliği", "on bir soru yerine")
# --- VIII
assert 0.78 < e["yakalanan"] / e["olay"] < 0.83 and 0.78 < t_["yakalanan"] / t_["olay"] < 0.83
bak("sonuc", "yedide birine indiren üç adım", "bir saniye dolayında", "olaylarının beşte dördünü, saatte 7 dakika dolayında", "saatte 10 dakikalık geniş", "9 milyar parametreli karar modeli")
print("denetlenen", n, "| uymayan", len(kotu))
print("\n".join(kotu))
# --- kapsanmayan sayilar: hicbir denetim parcasinin icinde kalmayan rakamlar (elle bakilir)
ort = [0] * len(metin)
for a_, b__ in kapsam:
    ort[a_:b__] = [1] * (b__ - a_)
kalan = []
for m in re.finditer(r"(?<![\w\\])[+-]?\d[\d.,/]*", metin):
    if not all(ort[m.start():m.end()]):
        kalan.append("%s  ...%s..." % (m.group(), metin[max(0, m.start() - 45):m.end() + 25]))
if "--kapsam" in __import__("sys").argv:
    print("kapsanmayan", len(kalan))
    print("\n".join(kalan))
for y in ("XX", "YONTEM", "DEFTER", "TEMIZ TEST", "SONUC.", "SONUCLARDAN", "TO BE WRITTEN"):
    if y in metin:
        print("doldurulacak yer:", y, metin.count(y))
