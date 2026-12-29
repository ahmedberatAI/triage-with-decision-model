# -*- coding: utf-8 -*-
"""Sunum icin gosterim videosu. Kartta kaydedilen canli kosularin (canli_son_*) gorsellestirilmesi: her an, o anda gercekten verilmis olan yargi gosterilir.
Etiketler yalnizca "gercek olay" seridi icin okunur. Kisi baslari bulaniklastirilir.
  python demo_video.py VIDEO_KOKU CIKTI.mp4            (sahneler: SAHNE listesi)
  python demo_video.py VIDEO_KOKU kare.png SAHNE T     (tek kare, denetim)"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import canli2
import common as C

G, Y, FPS = 1920, 1080, 25
F = "/mnt/c/Windows/Fonts/"
ZEMIN, KART, CIZGI, MUR, SOLUK, URUN, URUN_A, RAKIP, RAKIP_A, OLAY = "#FAF9F5", "#FFFFFF", "#E5E2D9", "#1F1E1D", "#6B6862", "#D97757", "#F6E4DB", "#5F6B7A", "#E4E7EB", "#3D3D3A"
TR = {"bicycle": "bisiklet", "car": "araç", "motorcycle": "motosiklet", "skateboarding": "kaykay", "hand_truck": "el arabası", "running": "koşma", "loitering": "oyalanma", "falling": "düşme",
      "fighting": "kavga", "throwing": "fırlatma", "jumping": "zıplama", "dancing": "dans", "too_close": "çok yakın", "bag": "çanta", None: "uyarı yok"}


def yz(ad, b, _o={}):
    k = (ad, b)
    if k not in _o:
        _o[k] = ImageFont.truetype(F + {"serif": "georgia.ttf", "sans": "segoeui.ttf", "yari": "seguisb.ttf", "italik": "georgiai.ttf"}[ad], b)
    return _o[k]


class Sahne(object):
    """kollar: [(klasor, baslik, renk, acik renk, model mi)]; ilk kolun kare kayitlarindaki kutular cizilir"""

    def __init__(self, kok, ds, vid, bas, son, baslik, alt, kollar, etiket=True):
        self.ds, self.vid, self.fps, self.baslik, self.alt = ds, vid, C.get_dataset_cfg(ds)["fps"], baslik, alt
        y = {"shanghaitech": kok + "/shanghaitech/testing/videos/%s.mp4", "avenue": kok + "/avenue/testing_videos/%s.avi"}[ds] % vid
        c = cv2.VideoCapture(y)
        self.K = []
        while True:
            ok, im = c.read()
            if not ok:
                break
            self.K.append(im)
        self.kol = []
        for kl, ad, r, ra, model in kollar:
            L = [json.loads(l) for l in open(os.path.join(C.SONUC, kl, vid + ".jsonl"), encoding="utf-8")]
            for x in L:
                x["dec"].setdefault("tur", max(int(x["dec"]["cat"]) - 1, 0))
            k = json.load(open(os.path.join(C.SONUC, kl, vid + ".karar.json"), encoding="utf-8")) if model else None
            tur = k["turler"] if k else list(C.get_dataset_cfg(ds)["cats"])
            S = canli2.canli_skor(L, len(tur), self.fps)
            self.kol.append({"ad": ad, "r": r, "ra": ra, "S": S, "tur": tur, "karar": k["karar"] if k else None, "L": L})
        self.bas, self.son = bas, min(son, len(self.K) / float(self.fps))
        self.olay = None
        if etiket:
            import temiz_test as TT
            self.olay = TT.etiket(ds, {vid: len(self.kol[0]["L"])})[vid]["anom"] > 0

    def goruntu(self, i):
        im, d = self.K[i].copy(), self.kol[-1]["L"][min(i, len(self.kol[-1]["L"]) - 1)]
        o_ = im.shape[1] / float(d["W"])
        O = [(o["c"], [o[k] * o_ for k in ("x", "y", "w", "h")]) for o in d["objs"] if o["p"] >= 0.35]
        for c, (x, y, w, h) in O:
            if c == 0:
                a, b, c_, e = int(max(x, 0)), int(max(y - .04 * h, 0)), int(min(x + w, im.shape[1])), int(min(y + .26 * h, im.shape[0]))
                if c_ - a > 2 and e - b > 2:
                    k = max(int(w * .7) | 1, 5)
                    im[b:e, a:c_] = cv2.GaussianBlur(im[b:e, a:c_], (k, k), 0)
        g, y_ = 1200, 675
        im = cv2.resize(im, (g, y_), interpolation=cv2.INTER_CUBIC)
        s = np.array([g / float(self.K[i].shape[1]), y_ / float(self.K[i].shape[0])] * 2)
        for c, k in O:
            x, y, w, h = np.array(k) * s
            cv2.rectangle(im, (int(x), int(y)), (int(x + w), int(y + h)), (255, 255, 255), 2, cv2.LINE_AA)
        return Image.fromarray(im[:, :, ::-1])

    def ciz(self, t):
        """t: sahnenin basindan saniye"""
        z = self.bas + t
        i = min(int(z * self.fps), len(self.K) - 1)
        im = Image.new("RGB", (G, Y), ZEMIN)
        d = ImageDraw.Draw(im)
        d.text((60, 40), "KARTTA CANLI KAYIT  ·  JETSON AGX XAVIER", font=yz("yari", 21), fill=URUN)
        d.text((58, 68), self.baslik, font=yz("serif", 46), fill=MUR)
        d.text((60, 130), self.alt, font=yz("sans", 25), fill=SOLUK)
        im.paste(self.goruntu(i), (60, 190))
        # sag sutun: iki mimarinin o anki durumu
        y0, h0 = 190, [230, 425]
        for q, h in zip(self.kol, h0):
            uy = q["S"][i].max() >= 0.5
            d.rounded_rectangle((1296, y0, 1860, y0 + h), 18, fill=q["ra"] if uy else KART, outline=q["r"] if uy else CIZGI, width=3 if uy else 2)
            d.text((1326, y0 + 22), q["ad"], font=yz("yari", 25), fill=MUR)
            tx = "Uyarı: " + TR.get(q["tur"][int(q["S"][i].argmax())], "?") if uy else "Sessiz"
            f = yz("serif", 42)
            d.ellipse((1326, y0 + 92, 1350, y0 + 116), fill=q["r"] if uy else "#C9C5BA")
            d.text((1366, y0 + 74), tx, font=f, fill=MUR if uy else SOLUK)
            if q["karar"] is None:
                d.text((1326, y0 + 160), "Her karede çalışır, sınırlar elle verilir", font=yz("sans", 23), fill=SOLUK)
            else:
                D = [k for k in q["karar"] if k["f"] / float(self.fps) + k["kareden_karara_ms"] / 1000.0 <= z]
                if D:
                    p = D[-1]["p"]
                    d.text((1326, y0 + 150), "Karar modelinin son yanıtı (%s s)" % ("%.2f" % (D[-1]["kareden_karara_ms"] / 1000.0)).replace(".", ","), font=yz("sans", 23), fill=SOLUK)
                    A = [None] + list(q["tur"])
                    for n, j in enumerate(np.argsort(p)[::-1][:4]):
                        yy = y0 + 198 + 50 * n
                        d.text((1326, yy), TR.get(A[j], str(A[j])), font=yz("sans", 24), fill=MUR)
                        d.rounded_rectangle((1560, yy + 8, 1560 + max(int(220 * p[j]), 3), yy + 28), 5, fill=q["r"] if j else "#B9B5AA")
                        d.text((1572 + int(220 * p[j]), yy), ("%.2f" % p[j]).replace(".", ","), font=yz("sans", 23), fill=SOLUK)
                else:
                    d.text((1326, y0 + 150), "İlk karar bekleniyor", font=yz("sans", 23), fill=SOLUK)
            y0 += h + 20
        # zaman seridi
        x0, x1, ys = 330, 1860, 905
        X = lambda s: x0 + (s - self.bas) / (self.son - self.bas) * (x1 - x0)  # noqa: E731
        S = ([("Gerçek olay", OLAY, self.olay)] if self.olay is not None else []) + [(q["kisa"], q["r"], q["S"].max(1) >= 0.5) for q in self.kol]
        for n, (ad, r, u) in enumerate(S):
            yy = ys + 42 * n
            d.text((60, yy - 5), ad, font=yz("sans", 23), fill=MUR)
            d.rounded_rectangle((x0, yy, x1, yy + 22), 5, fill="#EFECE3")
            for a, b in C.runs(np.asarray(u)):
                sa, sb = max(a / float(self.fps), self.bas), min((b + 1) / float(self.fps), z if n or self.olay is None else z, self.son)
                if sb > sa:
                    d.rectangle((X(sa), yy, X(sb), yy + 22), fill=r)
        d.line((X(z), ys - 12, X(z), ys + 42 * len(S) - 8), fill=MUR, width=3)
        return im


KURAL, SC = ("canli_son_%s_kural", "Referans: sayısal kurallar", RAKIP, RAKIP_A, False), ("canli_son_%s_sc", "Önerilen: yazılan kurallar + karar modeli", URUN, URUN_A, True)


def sahne(kok, ds, vid, bas, son, baslik, alt, kollar=(KURAL, SC), kisa=("Kurallar", "Önerilen sistem"), etiket=True):
    s = Sahne(kok, ds, vid, bas, son, baslik, alt, [(k[0] % ds if "%s" in k[0] else k[0],) + tuple(k[1:]) for k in kollar], etiket)
    for q, a in zip(s.kol, kisa):
        q["kisa"] = a
    return s


def kapak(baslik, alt, satir=()):
    im = Image.new("RGB", (G, Y), "#F0EEE6")
    d = ImageDraw.Draw(im)
    d.rectangle((160, 330, 280, 336), fill=URUN)
    d.text((158, 370), baslik, font=yz("serif", 76), fill=MUR)
    d.text((160, 490), alt, font=yz("italik", 36), fill=SOLUK)
    for n, s in enumerate(satir):
        d.text((160, 600 + 56 * n), s, font=yz("sans", 32), fill=MUR)
    return im


KAPAK = kapak("Sayı yerine cümle", "Kamera uyarılarına metin üretmeden karar veren 9 milyar parametreli model", ("Jetson AGX Xavier üzerinde canlı kayıtlar, gerçek hızında", "Ahmed Berat Özer"))
SON = kapak("Bütün işlem kart üzerinde", "İnternet, saha etiketi ve ek eğitim gerekmez")
AV = (KURAL, ("canli_son_avenue_sc" if os.path.isdir(os.path.join(C.SONUC, "canli_son_avenue_sc")) else "canli_son_avenue_sc_kismi",) + SC[1:])
SAHNE = [("avenue", "04", 12, 30, "Metro girişinde iki koşma", "Hazır kurallar kalabalığı dans sanıp neredeyse hiç susmaz; önerilen sistem iki koşmayı da bildirir, arada bir kez yanılır", AV),
         ("shanghaitech", "11_0176", 0, 14, "Yaya yolunda bisiklet", "Hazır kurallar bisiklet gelmeden iki kez boş uyarı verir; önerilen sistem susar, bisikleti yakalar"),
         ("shanghaitech", "03_0031", 6, 20, "Koşan kişi", "Hazır kurallar yürüyenlere “düşme” der; önerilen sistem susar, koşmayı iki saniye sonra bildirir"),
         ("avenue", "09", 8, 17, "Yanıldığı yer", "Kameraya yakın geçen yayalar: burada iki mimari de boş yere uyarıda kalır", AV)]


def film(kok, cikti, sahneler, bas_kart, son_kart):
    """Kareleri ffmpeg'e akitir. Her sahnenin basinda kisa gecis; sahne gercek hizinda oynar."""
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (G, Y), "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "3", "-preset", "medium",
                          "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", cikti], stdin=subprocess.PIPE)
    n, once = 0, None

    def bas(a, k=1):
        for _ in range(k):
            p.stdin.write(a.tobytes())

    def gecis(a, b, k=10):
        for q in range(1, k + 1):
            bas(np.uint8(a + (b.astype(np.float32) - a) * q / k))
        return k
    once = np.asarray(bas_kart)
    bas(once, int(3.5 * FPS))
    n += int(3.5 * FPS)
    for x in sahneler:
        s = sahne(kok, *x[:7], **(x[7] if len(x) > 7 else {}))
        ilk = np.asarray(s.ciz(0.0))
        n += gecis(once, ilk)
        for q in range(int((s.son - s.bas) * FPS)):
            once = np.asarray(s.ciz(q / float(FPS)))
            bas(once)
            n += 1
        bas(once, FPS // 2)
        n += FPS // 2
        print(x[0], x[1], "tamam", flush=True)
    b = np.asarray(son_kart)
    n += gecis(once, b)
    bas(b, 5 * FPS)
    p.stdin.close()
    p.wait()
    print("bitti: %.1f s, %.1f MB" % ((n + 5 * FPS) / float(FPS), os.path.getsize(cikti) / 1e6))


if __name__ == "__main__":
    kok, cikti = sys.argv[1:3]
    if cikti.endswith(".png"):
        n, t = int(sys.argv[3]), float(sys.argv[4])
        x = SAHNE[n]
        sahne(kok, *x[:7], **(x[7] if len(x) > 7 else {})).ciz(t).save(cikti)
        sys.exit()
    film(kok, cikti, SAHNE, KAPAK, SON)
