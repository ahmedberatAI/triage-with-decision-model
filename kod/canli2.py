# -*- coding: utf-8 -*-
"""Canli S1 / SH (kart): egitilmis karar modeli, istenirse her karede calisan hizli agla birlikte.
ds_dump.py --canli --decision sh|s1 ile kullanilir; cevrimdisi karsiligi karma.py (SH) ve s1_kos.py (S1).

* s1: 1,5 s'de bir pencere; son yargi yenisi gelene kadar gecerlidir.
* sc: LLM'in bir kez yazdigi C kurallari her karede calisir; uyari puani, kurallarin ve modelin son yargisinin log-olasilik ortalamasidir
  (sc_kol.py). Esikler etiketsiz bulunur (esik_etiketsiz.py) ve --esik dosyasindan okunur; puan, esik 0,5 olacak bicimde kaydirilir.
* sh: hizli ag (Ms) her karede calisir. Aday uyari (>= ESIK) surerken model bosaldikca, aday yokken 1,5 s'de bir cagrilir. Uyari
  skoru iki katmanin lojistik birlesimidir (katsayilar: karma_SH.json, yalnizca sentetik klipler).
GPU ortaktir: model karar verirken yeni kareler bekler. Yeni pencere ancak model bosken ve hat kameraya yetismisken kesilir.
"""
import json
import os
import threading
import time

import numpy as np

import features as F
import karar as K
import kurallar_c as KC
import mlp_np as M
import ozet2 as Z

P0, ESIK = 1.5, 0.2


def lo(p):
    p = min(max(float(p), 1e-3), 1 - 1e-3)
    return float(np.log(p / (1 - p)))


def uyari(p):
    """[1 + tur] olasilik -> [tur] uyari skoru: en olasi turde 1 - P(uyari yok)"""
    s = np.array(p[1:], float)
    s[s.argmax()] = 1.0 - p[0]
    return s


def kaydir(p, k):
    """Puanlarin log-olasiligini k kadar asagi kaydirir (esik_etiketsiz.kaydir ile ayni); k = 0: degismez"""
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return p if k == 0 else 1 / (1 + np.exp(k - np.log(p / (1 - p))))


class Motor2(object):
    """Model + ek agirlik + sabit onek (ve SH icin hizli ag + katsayilar); butun videolar icin bir kez yuklenir."""

    def __init__(self, gguf, dataset, ek, ag=None, katsayi=None, sozlesme=None, kural=None, esik=None):
        s = K.sozlesme_yukle(sozlesme or dataset)
        self.turler, self.duzen = list(s["alerts"]), "s1 eski"
        self.km = K.KararMotoru(gguf, yari=1, ek=ek)
        onek, soru = K.eski_duzen(K.onek_metni2(s, P0))
        self.km.onek(onek)
        self.onek_tok, self.onek_ms = self.km.onek_tok, self.km.onek_ms
        self.S = self.km.sorular([soru], len(self.turler) + 1)
        self.ag, self.c1, self.c0, self.kural = None, None, None, None
        self.kuralsiz = []
        e = {"model": 0.5, "sc": 0.5}
        if esik:
            with open(os.path.expanduser(esik)) as f:
                e.update(json.load(f))
        self.ke, self.kesc = float(np.log(e["model"] / (1 - e["model"]))), float(np.log(e["sc"] / (1 - e["sc"])))
        self.ke_yeni = float(np.log(e.get("yeni", 0.6) / (1 - e.get("yeni", 0.6))))  # kuralsiz turlerde modelin tek basina esigi (S30: 0,60)
        if kural:
            with open(os.path.expanduser(kural), encoding="utf-8") as f:
                self.kural = json.load(f)
            self.kuralsiz = [i for i, t in enumerate(self.turler) if not (self.kural["alerts"].get(t) or {}).get("any")]
        if ag:
            self.ag = M.MLP.load(os.path.expanduser(ag))
            with open(os.path.expanduser(katsayi)) as f:
                k = json.load(f)[dataset]
            self.c1, self.c0 = np.array(k["model_varken"]), np.array(k["model_yokken"])
        for _ in range(2):  # isinma: ilk cagrilar GPU cekirdeklerini yukledigi icin yavastir
            self.karar("Nobody is in view.")

    def karar(self, metin):
        """-> ([1 + tur] olasilik, sureler)"""
        lg, _, ms = self.km.karar(metin, self.S)
        return K.p_secim(lg)[0], ms

    def kapat(self):
        self.km.close()


class Karar2(object):
    """aralik: verilirse cevrimdisi denetim kipi; karar aninda hesaplanir ve iki karar arasi en az bu kadar karedir (karma.zamanla)"""

    def __init__(self, motor, fps, sh, gecikme_kare=3, aralik=None):
        sc = sh == "sc"
        sh = sh in (True, "sh")
        self.m, self.fps, self.sh, self.sc, self.aralik = motor, float(fps), sh, sc, aralik
        self.oz = Z.yeni(fps, P0)
        self.fx = F.FeatureExtractor(fps=fps) if sh or sc else None
        self.ka = KC.KuralAkisi(motor.kural, motor.turler, fps) if sc else None
        self.a, self.y = 1 - float(np.exp(-1.0 / (0.4 * fps))), None
        self.adim, self.gec_ms = max(int(round(fps * P0)), 1), gecikme_kare * 1000.0 / fps
        self.n = self.bos_n = 0
        self.son_pencere, self.yok = -1, np.array([1.0] + [0.0] * len(motor.turler))
        self.son = None  # (olasilik, karar anindaki hizli skor, kare)
        self.bekleyen, self.mesgul, self.dur, self.kayit, self.hata = None, False, False, [], None
        self.kos = threading.Condition()
        self.th = threading.Thread(target=self._isci, daemon=True)
        self.th.start()

    def _skor(self, P, f):
        q = self.son
        if self.sc:  # f: C kurallarinin tur puanlari
            p = None if q is None else np.array(q[0], float)
            j = -1 if q is None else int(p[1:].argmax())
            yeni = j if j in self.m.kuralsiz else -1  # sozlesmeye sonradan eklenen, C'de kurali olmayan tur: yalniz modelin puani, modelin kendi esigiyle
            if yeni >= 0:
                y = float(kaydir(1.0 - p[0], self.m.ke_yeni))
                s = np.delete(p[1:], self.m.kuralsiz).max() * np.eye(len(f))[int(np.argmax([-1.0 if i in self.m.kuralsiz else v for i, v in enumerate(p[1:])]))]
            else:
                s = np.zeros(len(self.m.turler)) if q is None else kaydir(uyari(q[0]), self.m.ke)
            m = 0.5 * (lo(f.max()) + lo(s.max())) - self.m.kesc
            o = float(1 / (1 + np.exp(-m))), int(np.argmax([lo(a) + lo(b) for a, b in zip(f, s)]))
            return (y, yeni) if yeni >= 0 and y > o[0] else o
        if not self.sh:
            s = np.zeros(len(self.m.turler)) if q is None else kaydir(uyari(q[0]), self.m.ke)
            return float(s.max()), int(s.argmax())
        c = self.m.c0 if q is None else self.m.c1
        x = [lo(f), lo(self.y), 0.0 if q is None else lo(1 - q[0][0]), 0.0 if q is None else q[1], 1.0]
        th, tm = P[1:], self.yok[1:] if q is None else q[0][1:]
        s = 1 / (1 + np.exp(-np.clip(np.dot(x, c), -30, 30)))
        return float(s), int((max(self.m.c1[0] + self.m.c1[1], 0) * th + max(self.m.c1[2], 0) * tm).argmax())

    def step(self, rec):
        t0 = time.perf_counter()
        i, f, P = self.n, 0.0, None
        self.n += 1
        self.oz.update(rec)
        if self.sh:
            P = self.m.ag.forward(self.fx.update(rec)[None, :])[0]
            f = float(1.0 - P[0])
            self.y = f if self.y is None else self.y + self.a * (f - self.y)
        elif self.sc:
            f = self.ka.step(self.fx.update(rec), KC.sinif_guvenleri([rec])[0])
        with self.kos:
            s, t = self._skor(P, f)
            kf = -1 if self.son is None else self.son[2]
        bos = (i >= self.son_pencere + self.aralik or self.son_pencere < 0) if self.aralik else (not self.mesgul and rec.get("pl_ms", 0.0) <= self.gec_ms)
        if bos and (i - self.son_pencere >= self.adim or (self.sh and f >= ESIK and i + 1 >= 0.5 * self.fps)):
            self.son_pencere, b = i, lo(self.y) if self.sh else 0.0
            if self.oz.bos():  # izlenen bir sey yok: model calismaz
                self.bos_n += 1
                with self.kos:
                    self.son = (self.yok, b, i)
            else:
                o = Z.metin(self.oz.olcum())
                if self.aralik:
                    p, ms = self.m.karar(o)
                    self.son = (p, b, i)
                    self.kayit.append({"f": i, "p": [round(float(v), 5) for v in p]})
                else:
                    with self.kos:
                        self.mesgul = True
                        self.bekleyen = (i, t0 - rec.get("pl_ms", 0.0) / 1000.0, t0, o, b)
                        self.kos.notify()
        d = {"score": round(s, 5), "tur": t, "cat": t + 1 if s >= 0.5 else 0, "kf": kf, "lat_ms": round((time.perf_counter() - t0) * 1000.0, 3)}
        if self.sh:
            d["h"] = [round(float(v), 4) for v in P]
        return d

    def _isci(self):
        while True:
            with self.kos:
                while self.bekleyen is None and not self.dur:
                    self.kos.wait()
                if self.bekleyen is None:
                    return
                i, kamera, hazir, o, b = self.bekleyen
                self.bekleyen = None
            try:
                p, ms = self.m.karar(o)
            except Exception as e:  # noqa
                self.hata = repr(e)
                return  # mesgul kalir: yeni pencere gonderilmez, hata kayda gecer
            t = time.perf_counter()
            self.kayit.append({"f": i, "kareden_karara_ms": round((t - kamera) * 1000.0, 1), "ozetten_karara_ms": round((t - hazir) * 1000.0, 1),
                               "model_ms": round(ms["toplam_ms"], 1), "ozet_tok": ms["ozet_tok"], "p": [round(float(v), 5) for v in p], "ozet": o})
            with self.kos:
                self.son = (p, b, i)
                self.mesgul = False

    def bitir(self):
        with self.kos:
            self.dur = True
            self.kos.notify()
        self.th.join(30)
        return {"karar": self.kayit, "bos_pencere": self.bos_n, "turler": self.m.turler, "duzen": self.m.duzen, "kip": "sh" if self.sh else "sc" if self.sc else "s1", "hata": self.hata}


def canli_skor(kareler, n_tur, fps):
    """Kare kayitlarindan (pl_ms, dec) duvar saatine gore skor: her an, skoru en son cikmis karenin yargisi gecerlidir -> [T, tur]"""
    T = len(kareler)
    cik = np.maximum.accumulate([j + (max(r.get("pl_ms", 0.0), 0.0) + r["dec"]["lat_ms"]) * fps / 1000.0 for j, r in enumerate(kareler)])
    son, S = np.searchsorted(cik, np.arange(T) + 1e-6, side="right") - 1, np.zeros((T, n_tur), np.float32)
    for t, j in enumerate(son):
        if j >= 0:
            S[t, kareler[j]["dec"]["tur"]] = kareler[j]["dec"]["score"]
    return S
