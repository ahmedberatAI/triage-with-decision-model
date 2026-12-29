# -*- coding: utf-8 -*-
"""Gosterim videosu, 29 Aralik surumu: (1) sistem calisirken eklenen Turkce cumle, (2) hazir kurallar / yazilan kurallar yan yana, (3) yanildigi yer.
Butun goruntuler kartta kaydedilen canli kosulardandir; her an, o anda gercekten verilmis yargi gosterilir. Kisi baslari bulaniktir.
  python demo_video2.py VIDEO_KOKU GOSTERIM.mp4 CIKTI.mp4 | ... kare.png SAHNE T"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import canli2  # noqa: E402
import common as C  # noqa: E402
import demo_video as D  # noqa: E402

G, Y, FPS = D.G, D.Y, D.FPS
CUMLE = "Yaya yolunda tekerlekli bir şey var; sürülmesi, itilmesi ya da park edilmesi fark etmez, bu yol yalnızca yayalar içindir."
AD = {"running": "koşma", "loitering": "oyalanma", "falling": "düşme", "fighting": "kavga", "throwing": "fırlatma", "jumping": "zıplama", "tekerlekli": "tekerlekli", None: "uyarı yok"}


def sar(d, metin, f, en):
    L, s = [], ""
    for w in metin.split():
        if d.textlength((s + " " + w).strip(), font=f) > en:
            L.append(s)
            s = w
        else:
            s = (s + " " + w).strip()
    return L + [s]


class CumleSahne(object):
    """c29_gosterim_tr: dort kayit art arda; 11,1. saniyede sozlesmeye Turkce cumle eklenir"""
    fps = 24.0

    def __init__(self, mp4, bas, son):
        d = os.path.join(C.SONUC, "c29_gosterim_tr")
        self.L = [json.loads(l) for l in open(os.path.join(d, "gosterim01.jsonl"), encoding="utf-8")]
        self.k = json.load(open(os.path.join(d, "gosterim01.karar.json"), encoding="utf-8"))
        self.z = json.load(open(os.path.join(C.SONUC, "pc", "c29_gosterim.json"), encoding="utf-8"))
        self.j = self.k["turler"].index("tekerlekli")
        self.S = canli2.canli_skor(self.L, len(self.k["turler"]), self.fps)
        c, self.K = cv2.VideoCapture(mp4), []
        while True:
            ok, im = c.read()
            if not ok:
                break
            self.K.append(im)
        self.bas, self.son = bas, min(son, len(self.K) / self.fps)
        g = [x for x in self.z["gpu"] if x[0] >= 0]
        self.g = [(g[i][0], np.mean([x[1] for x in g[max(i - 2, 0):i + 3]])) for i in range(len(g))]

    def goruntu(self, i):
        im, r = self.K[i].copy(), self.L[i]
        s = im.shape[1] / float(r["W"])
        O = [(q["c"], [q[z] * s for z in ("x", "y", "w", "h")]) for q in r["objs"] if q["p"] >= 0.3]
        for c, (x, y, w, h) in O:
            R = (x - .2 * w, y - .07 * h, x + 1.2 * w, y + .28 * h) if c == 0 else (x + .45 * w, y + .18 * h, x + .93 * w, y + .56 * h) if c in (2, 5, 7) and w > 90 else None
            if R:
                a, b, e, f = max(int(R[0]), 0), max(int(R[1]), 0), min(int(R[2]), im.shape[1]), min(int(R[3]), im.shape[0])
                if e - a > 2 and f - b > 2:
                    q = max(int(w * .7) | 1, 7) if c == 0 else 31
                    im[b:f, a:e] = cv2.GaussianBlur(im[b:f, a:e], (q, q), 0)
        g, y_ = 1200, 673
        im = cv2.resize(im, (g, y_), interpolation=cv2.INTER_CUBIC)
        z = g / float(self.K[i].shape[1])
        for c, (x, y, w, h) in O:
            t = c in (1, 2, 3, 5, 7, 36)
            cv2.rectangle(im, (int(x * z), int(y * z)), (int((x + w) * z), int((y + h) * z)), (87, 119, 217) if t else (255, 255, 255), 4 if t else 1, cv2.LINE_AA)
        return Image.fromarray(im[:, :, ::-1])

    def ciz(self, t):
        z = self.bas + t
        i = min(int(z * self.fps), len(self.K) - 1)
        im = Image.new("RGB", (G, Y), D.ZEMIN)
        d = ImageDraw.Draw(im)
        ek, hz = self.z["eklendi"], self.z["hazir"]
        d.text((60, 40), "KARTTA CANLI KAYIT  ·  JETSON AGX XAVIER  ·  İNTERNET KULLANMADAN", font=D.yz("yari", 21), fill=D.URUN)
        d.text((58, 68), "Sistem çalışırken tek cümle eklenir", font=D.yz("serif", 46), fill=D.MUR)
        d.text((60, 130), "Kural yazılmaz, eğitim yapılmaz, sistem durmaz. Aynı kameranın dört kaydı art arda oynar.", font=D.yz("sans", 25), fill=D.SOLUK)
        im.paste(self.goruntu(i), (60, 190))
        # sag ust: sozlesme
        d.rounded_rectangle((1296, 190, 1860, 482), 18, fill=D.KART, outline=D.CIZGI, width=2)
        d.text((1326, 208), "Saha sözleşmesi", font=D.yz("yari", 25), fill=D.MUR)
        d.text((1326, 246), "Koşma, düşme, kavga, fırlatma…  (yazılan kurallar)", font=D.yz("sans", 21), fill=D.SOLUK)
        if z >= ek - 2.5:  # yazma canlandirmasi: cumle, eklendigi anda tamamlanmis olur
            n = len(CUMLE) if z >= ek else int(len(CUMLE) * (z - ek + 2.5) / 2.5)
            d.rounded_rectangle((1314, 284, 1842, 432), 12, fill=D.URUN_A, outline=D.URUN, width=2)
            for q, s in enumerate(sar(d, CUMLE, D.yz("italik", 23), 492)):
                once = sum(len(x) + 1 for x in sar(d, CUMLE, D.yz("italik", 23), 492)[:q])
                d.text((1332, 294 + 33 * q), s[:max(n - once, 0)], font=D.yz("italik", 23), fill=D.MUR)
            st = "yazılıyor…" if z < ek else "kart cümleyi okuyor…" if z < hz else ("%.1f saniyede devreye girdi" % (hz - ek)).replace(".", ",")
            d.text((1326, 442), st, font=D.yz("yari", 23), fill=D.URUN)
        else:
            d.text((1326, 330), "Tekerlekli araçlar sözleşmede yok.", font=D.yz("sans", 23), fill=D.SOLUK)
        # sag alt: karar modeli
        uy = self.S[i, self.j] >= 0.5
        d.rounded_rectangle((1296, 502, 1860, 863), 18, fill=D.URUN_A if uy else D.KART, outline=D.URUN if uy else D.CIZGI, width=3 if uy else 2)
        d.text((1326, 520), "Karar modeli  (9 milyar parametre)", font=D.yz("yari", 25), fill=D.MUR)
        d.ellipse((1326, 582, 1350, 606), fill=D.URUN if uy else "#C9C5BA")
        d.text((1366, 564), "Uyarı: tekerlekli" if uy else "Uykuda" if z < hz else "Uyarı yok", font=D.yz("serif", 42), fill=D.MUR if uy else D.SOLUK)
        Q = [k for k in self.k["karar"] if k["f"] / self.fps + k["kareden_karara_ms"] / 1000.0 <= z]
        if Q:
            p, A = Q[-1]["p"], [None] + list(Q[-1]["turler"])
            d.text((1326, 636), "Son yanıt, kareden %s s sonra" % ("%.2f" % (Q[-1]["kareden_karara_ms"] / 1000.0)).replace(".", ","), font=D.yz("sans", 23), fill=D.SOLUK)
            for n, q in enumerate(np.argsort(p)[::-1][:4]):
                yy = 682 + 43 * n
                d.text((1326, yy), AD.get(A[q], str(A[q])), font=D.yz("sans", 24), fill=D.MUR)
                d.rounded_rectangle((1540, yy + 8, 1540 + max(int(230 * p[q]), 3), yy + 28), 5, fill=D.URUN if A[q] == "tekerlekli" else "#B9B5AA")
                d.text((1552 + int(230 * p[q]), yy), ("%.2f" % p[q]).replace(".", ","), font=D.yz("sans", 23), fill=D.SOLUK)
        else:
            d.text((1326, 636), "Kuralı olmayan bir tür yokken çalışmaz", font=D.yz("sans", 23), fill=D.SOLUK)
        # zaman seridi
        x0, x1, ys = 330, 1860, 893
        X = lambda s: x0 + (s - self.bas) / (self.son - self.bas) * (x1 - x0)  # noqa: E731
        for n, (ad, r, A) in enumerate((("Tekerlekli olay", D.OLAY, self.z["olay"]), ("Uyarı", D.URUN, self.z["uyari"]))):
            yy = ys + 36 * n
            d.text((60, yy - 6), ad, font=D.yz("sans", 23), fill=D.MUR)
            d.rounded_rectangle((x0, yy, x1, yy + 20), 5, fill="#EFECE3")
            for a, b in A:
                a, b = max(a, self.bas), min(b, z, self.son)
                if b > a:
                    d.rectangle((X(a), yy, X(b), yy + 20), fill=r)
        yy = ys + 78
        d.text((60, yy + 12), "GPU yükü", font=D.yz("sans", 23), fill=D.MUR)
        P = [(X(a), yy + 62 - 0.6 * b) for a, b in self.g if self.bas <= a <= z]
        if len(P) > 1:
            d.polygon([(P[0][0], yy + 62)] + P + [(P[-1][0], yy + 62)], fill="#EFC9B8")
            d.line(P, fill=D.URUN, width=3)
        d.line((x0, yy + 62, x1, yy + 62), fill=D.CIZGI, width=2)
        if z >= ek:
            d.line((X(ek), ys - 14, X(ek), yy + 62), fill=D.URUN, width=3)
        d.line((X(z), ys - 14, X(z), yy + 62), fill=D.MUR, width=3)
        return im


class CiftSahne(D.Sahne):
    """iki kural duzeni yan yana; D.Sahne'nin yerlesimi, esit iki kutu"""
    NOT = ("Sınırları kullanıcı elle verir", "Sınırları dil modeli, sahanın yazılı tarifinden bir kez yazdı")

    def goruntu(self, i):
        """D.Sahne.goruntu ile ayni; hizli harekette kutu geride kaldigi icin bulanik alan genis ve komsu karelerin kutularini da kapsar"""
        im, L = self.K[i].copy(), self.kol[-1]["L"]
        o_ = im.shape[1] / float(L[0]["W"])
        ku = lambda j: [(o["c"], [o[k] * o_ for k in ("x", "y", "w", "h")]) for o in L[min(max(j, 0), len(L) - 1)]["objs"] if o["p"] >= 0.3]  # noqa: E731
        m = np.zeros(im.shape[:2], np.uint8)
        for j in range(i - 6, i + 11, 2):
            for c, (x, y, w, h) in ku(j):
                if c == 0:
                    pay = 0.3 * w
                    m[max(int(y - .08 * h), 0):max(int(y + .28 * h), 0), max(int(x - pay), 0):max(int(x + w + pay), 0)] = 255
        q = max(im.shape[1] // 14 | 1, 21)
        bl = cv2.GaussianBlur(im, (q, q), 0)
        m = cv2.GaussianBlur(m, (15, 15), 0)[..., None] / 255.0
        im = np.uint8(im * (1 - m) + bl * m)
        g, y_ = 1200, 675
        im = cv2.resize(im, (g, y_), interpolation=cv2.INTER_CUBIC)
        s = np.array([g / float(self.K[i].shape[1]), y_ / float(self.K[i].shape[0])] * 2)
        for c, k in ku(i):
            x, y, w, h = np.array(k) * s
            cv2.rectangle(im, (int(x), int(y)), (int(x + w), int(y + h)), (255, 255, 255), 2, cv2.LINE_AA)
        return Image.fromarray(im[:, :, ::-1])

    def ciz(self, t):
        z = self.bas + t
        i = min(int(z * self.fps), len(self.K) - 1)
        im = Image.new("RGB", (G, Y), D.ZEMIN)
        d = ImageDraw.Draw(im)
        d.text((60, 40), "KARTTA CANLI KAYIT  ·  JETSON AGX XAVIER", font=D.yz("yari", 21), fill=D.URUN)
        d.text((58, 68), self.baslik, font=D.yz("serif", 46), fill=D.MUR)
        d.text((60, 130), self.alt, font=D.yz("sans", 25), fill=D.SOLUK)
        im.paste(self.goruntu(i), (60, 190))
        for n, q in enumerate(self.kol):
            y0, uy = 190 + 347 * n, q["S"][i].max() >= 0.5
            d.rounded_rectangle((1296, y0, 1860, y0 + 327), 18, fill=q["ra"] if uy else D.KART, outline=q["r"] if uy else D.CIZGI, width=3 if uy else 2)
            d.text((1326, y0 + 24), q["ad"], font=D.yz("yari", 27), fill=D.MUR)
            d.ellipse((1326, y0 + 112, 1350, y0 + 136), fill=q["r"] if uy else "#C9C5BA")
            d.text((1366, y0 + 92), "Uyarı: " + D.TR.get(q["tur"][int(q["S"][i].argmax())], "?") if uy else "Sessiz", font=D.yz("serif", 46), fill=D.MUR if uy else D.SOLUK)
            for m, s in enumerate(sar(d, self.NOT[n], D.yz("sans", 23), 500)):
                d.text((1326, y0 + 196 + 32 * m), s, font=D.yz("sans", 23), fill=D.SOLUK)
        x0, x1, ys = 330, 1860, 905
        X = lambda s: x0 + (s - self.bas) / (self.son - self.bas) * (x1 - x0)  # noqa: E731
        for n, (ad, r, u) in enumerate([("Gerçek olay", D.OLAY, self.olay)] + [(q["kisa"], q["r"], q["S"].max(1) >= 0.5) for q in self.kol]):
            yy = ys + 42 * n
            d.text((60, yy - 5), ad, font=D.yz("sans", 23), fill=D.MUR)
            d.rounded_rectangle((x0, yy, x1, yy + 22), 5, fill="#EFECE3")
            for a, b in C.runs(np.asarray(u)):
                sa, sb = max(a / float(self.fps), self.bas), min((b + 1) / float(self.fps), z, self.son)
                if sb > sa:
                    d.rectangle((X(sa), yy, X(sb), yy + 22), fill=r)
        d.line((X(z), ys - 12, X(z), ys + 118), fill=D.MUR, width=3)
        return im


KURAL = ("canli_son_%s_kural", "Hazır kurallar", D.RAKIP, D.RAKIP_A, False)
YAZ = ("c29_kural_%s", "Yazılan kurallar", D.URUN, D.URUN_A, False)


def cift(kok, ds, vid, bas, son, baslik, alt):
    s = CiftSahne(kok, ds, vid, bas, son, baslik, alt, [(k[0] % ds,) + k[1:] for k in (KURAL, YAZ)])
    t = json.load(open(os.path.join(C.SONUC, "c29_kural_%s" % ds, vid + ".karar.json"), encoding="utf-8"))["turler"]
    s.kol[1]["tur"] = t
    s.kol[1]["S"] = canli2.canli_skor(s.kol[1]["L"], len(t), s.fps)
    s.kol[0]["kisa"], s.kol[1]["kisa"] = "Hazır kurallar", "Yazılan kurallar"
    return s


def sahneler(kok, mp4):
    return [lambda: CumleSahne(mp4, 0, 57.1),
            lambda: cift(kok, "avenue", "03", 7, 28, "Metro girişinde iki koşma", "Hazır kurallar kalabalığı dans sanıp neredeyse hiç susmaz; yazılan kurallar iki koşmayı da bildirir, arada kısa süre yanılır"),
            lambda: cift(kok, "shanghaitech", "03_0031", 6, 20, "Koşan kişi", "Hazır kurallar yürüyenlere “düşme” der; yazılan kurallar susar, koşanı bildirir"),
            lambda: cift(kok, "avenue", "09", 8, 17, "Yanıldığı yer", "Kameraya yakın geçen yayalar: burada iki düzen de boş yere uyarıda kalır")]


KAPAK = D.kapak("Cümleyle kurulan kamera", "9 milyar parametreli karar modeli, Jetson AGX Xavier üzerinde", ("Kartta canlı kayıtlar, gerçek hızında", "Ahmed Berat Özer"))
SON = D.kapak("Bütün işlem kart üzerinde", "Saha etiketi, ek eğitim ve çalışma sırasında internet gerekmez")


def film(cikti, S):
    import subprocess
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (G, Y), "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "6", "-preset", "medium",
                          "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", cikti], stdin=subprocess.PIPE)
    n = [0]

    def bas(a, k=1):
        for _ in range(k):
            p.stdin.write(a.tobytes())
        n[0] += k
    once = np.asarray(KAPAK)
    bas(once, int(3.0 * FPS))
    for f in S:
        s = f()
        ilk = np.asarray(s.ciz(0.0))
        for q in range(1, 11):
            bas(np.uint8(once + (ilk.astype(np.float32) - once) * q / 10))
        for q in range(int((s.son - s.bas) * FPS)):
            once = np.asarray(s.ciz(q / float(FPS)))
            bas(once)
        bas(once, FPS // 2)
        print("sahne tamam", flush=True)
    b = np.asarray(SON)
    for q in range(1, 11):
        bas(np.uint8(once + (b.astype(np.float32) - once) * q / 10))
    bas(b, 4 * FPS)
    p.stdin.close()
    p.wait()
    print("bitti: %.1f s, %.1f MB" % (n[0] / float(FPS), os.path.getsize(cikti) / 1e6))


if __name__ == "__main__":
    kok, mp4, cikti = sys.argv[1:4]
    S = sahneler(kok, mp4)
    if cikti.endswith(".png"):
        S[int(sys.argv[4])]().ciz(float(sys.argv[5])).save(cikti)
    else:
        film(cikti, S)
