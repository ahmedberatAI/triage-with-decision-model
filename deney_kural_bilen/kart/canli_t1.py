# -*- coding: utf-8 -*-
"""T1, kartta canli: hazir kurallar her karede, karar modeli 1,5 s'de bir; iki puanin olaysiz kayittaki nadirligi carpilir. Bulut yok.
ds_dump_t1.py bu siniflari canli2'nin yerine koyar (--decision s1). Tablolar ve esik: t1_tablo.npz (donmus).
IKI_KIP=1 -> SON MIMARI (M): bilinen turlerde yalniz kalibre kurallar (kural nadirligi, esik 3,007); kurali olmayan tur varsa model uyanir ve
yalniz o turun uyarisini verir (1 - P(uyari yok) >= 0,60). Puanlar karismaz; kuralsiz tur yoksa model hic calismaz. Ortam: MODELSIZ=1 -> yalniz kural nadirligi, esik 3,007 (T0). EKLE=<sozlesme>@<saniye> -> o saniyede yeni sozlesme."""
import os
import threading
import time

import numpy as np

import features as F
import karar as K
import ozet2 as Z
import rules as R

P0 = 1.5
IKI_KIP = os.environ.get("IKI_KIP") == "1"
ESIK_KURAL = 3.007
BU = os.path.dirname(os.path.abspath(__file__))
SON = [None]  # calisan karar nesnesi (ds_dump_t1: hat kapanmadan once model beklenir)


class Tablo(object):
    def __init__(self, x, q):
        self.x, self.q = x, np.r_[-np.log(q), -np.log(1e-3)]

    def __call__(self, s):
        return float(self.q[np.searchsorted(self.x, s, side="left")])


class Kurulum(object):
    """Bir sozlesmenin modele hazirlanmis hali; butun olarak takas edilir."""

    def __init__(self, s, tb, km, ilk=False):
        self.turler = list(s["alerts"])
        self.pr = R.default_params(self.turler)
        self.kurali = [t in tb and self.pr["cats"][t].get("enabled", False) for t in self.turler]
        self.model_gerek = km is not None and not (IKI_KIP and all(self.kurali))
        self.S, self.onek_tok, self.onek_ms = None, 0, 0.0
        if self.model_gerek or (km is not None and ilk):
            onek, soru = K.eski_duzen(K.onek_metni2(s, P0))
            km.onek(onek)
            self.onek_tok, self.onek_ms = km.onek_tok, km.onek_ms
            self.S = km.sorular([soru], len(self.turler) + 1)


class MotorT1(object):
    def __init__(self, gguf, dataset, ek=None, ag=None, katsayi=None, sozlesme=None, kural=None, esik=None):
        z = np.load(os.path.join(BU, "t1_tablo.npz"))
        self.tb = {k[2:]: Tablo(z[k], z["q_" + k[2:]]) for k in z.files if k[:2] == "x_"}
        self.qm = self.tb.pop("model")
        self.duzen, self.taban = "t1", K.sozlesme_yukle(sozlesme or dataset)
        self.km = None if os.environ.get("MODELSIZ") == "1" else K.KararMotoru(gguf, yari=1)
        self.esik = ESIK_KURAL if self.km is None else float(z["esik"][0])
        self.ilk = Kurulum(self.taban, self.tb, self.km, ilk=True)  # ilk kurulum her zaman islenir: GPU cekirdekleri isinsin
        self.onek_tok, self.onek_ms = self.ilk.onek_tok, self.ilk.onek_ms
        if self.km is not None:  # ilk cagrilar GPU cekirdeklerini yukler
            for _ in range(2):
                self.km.karar("Nobody is in view.", self.ilk.S)

    def kapat(self):
        if self.km is not None:
            self.km.close()


class KararT1(object):
    def __init__(self, motor, fps, _kip=None, gecikme_kare=3):
        self.m, self.fps, self.kur = motor, float(fps), motor.ilk
        self.oz, self.fx = Z.yeni(fps, P0), F.FeatureExtractor(fps=fps)
        self.ks = R.RuleState(self.kur.pr, self.kur.turler)
        self.adim, self.gec_ms = max(int(round(fps * P0)), 1), gecikme_kare * 1000.0 / fps
        self.son, self.n, self.son_pencere, self.bos_n = None, 0, -1, 0
        self.is_, self.mesgul, self.dur, self.kayit, self.degisim, self.hata = None, False, False, [], [], None
        e = os.environ.get("EKLE", "")
        self.ekle = (K.sozlesme_yukle(e.split("@")[0]), int(round(float(e.split("@")[1]) * fps))) if e else None
        self.istek, self.ad = None, list(self.kur.turler)
        self.kos = threading.Condition()
        self.th = threading.Thread(target=self._isci, daemon=True)
        self.th.start()
        self.kapali, SON[0] = False, self

    def sustur(self, sure=10.0):
        """Yeni karar baslatmaz, surmekte olani bekler. Algilayici GPU'dan kaldirilirken model karari surerse CUDA hatasi olusuyordu."""
        self.kapali, t = True, time.time()
        while self.mesgul and self.hata is None and time.time() - t < sure:
            time.sleep(0.005)

    def _numara(self, t):
        if t not in self.ad:
            self.ad.append(t)
        return self.ad.index(t)

    def step(self, rec):
        t0 = time.perf_counter()
        i, self.n = self.n, self.n + 1
        kamera = t0 - rec.get("pl_ms", 0.0) / 1000.0
        self.oz.update(rec)
        x = self.fx.update(rec)
        with self.kos:
            q, kur = self.son, self.kur
            if self.ekle and i == self.ekle[1]:
                self.istek = (self.ekle[0], t0, i)
            if self.istek is not None and not self.mesgul:
                self.mesgul, self.is_, self.istek = True, ("sozlesme",) + self.istek, None
                self.kos.notify()
        if self.ks.params is not kur.pr:  # yeni sozlesme: kural sayaclari yeni tur sirasiyla bastan
            self.ks = R.RuleState(kur.pr, kur.turler)
        s = self.ks.step(x)
        L = [self.m.tb[t](float(v)) if k else 0.0 for t, k, v in zip(kur.turler, kur.kurali, s)]
        j = int(np.argmax(L))
        z, t, kf = L[j], kur.turler[j], -1
        if IKI_KIP:
            y = 1.0 / (1.0 + float(np.exp(-(z - ESIK_KURAL))))
            if q is not None and kur.model_gerek:
                a, kf = int(np.argmax(q[0][1:])), q[2]
                if not q[1].kurali[a]:  # modelin en olasi secenegi kurali olmayan bir tur: yalniz modelin puani
                    m = min(max(1.0 - float(q[0][0]), 1e-6), 1 - 1e-6)
                    m = 1.0 / (1.0 + float(np.exp(np.log(0.6 / 0.4) - np.log(m / (1 - m)))))
                    if m > y:
                        y, t = m, q[1].turler[a]
        else:
            if q is not None:
                p, kf = q[0], q[2]
                z += self.m.qm(round(1.0 - float(p[0]), 5))
                a = int(np.argmax(p[1:]))
                if not q[1].kurali[a]:  # kurali olmayan tur modelin en olasi secenegi: uyari ona yazilir
                    t = q[1].turler[a]
            y = 1.0 / (1.0 + float(np.exp(-(z - self.m.esik))))
        if self.m.km is not None and kur.model_gerek and not self.kapali and not self.mesgul and rec.get("pl_ms", 0.0) <= self.gec_ms and (self.son_pencere < 0 or i - self.son_pencere >= self.adim) and i + 1 >= self.adim:
            self.son_pencere = i
            if self.oz.bos():
                self.bos_n += 1
                with self.kos:
                    self.son = (np.array([1.0] + [0.0] * len(kur.turler)), kur, i)
            else:
                o = Z.metin(self.oz.olcum())
                with self.kos:
                    self.mesgul, self.is_ = True, ("karar", o, kamera, t0, i, kur)
                    self.kos.notify()
        n = self._numara(t)
        return {"score": round(y, 5), "tur": n, "cat": n + 1 if y >= 0.5 else 0, "kf": kf, "lat_ms": round((time.perf_counter() - t0) * 1000.0, 3)}

    def _isci(self):
        while True:
            with self.kos:
                while self.is_ is None and not self.dur:
                    self.kos.wait()
                if self.is_ is None:
                    return
                is_, self.is_ = self.is_, None
            try:
                if is_[0] == "sozlesme":
                    _, s, istek, kare = is_
                    k = Kurulum(s, self.m.tb, self.m.km)
                    z = time.perf_counter()
                    with self.kos:
                        self.kur, self.son, self.son_pencere, self.mesgul = k, None, -1, False
                        self.degisim.append({"kare": kare, "tur": k.turler[-1], "onek_tok": k.onek_tok, "onek_ms": round(k.onek_ms, 1), "hazir_ms": round(1000 * (z - istek), 1), "_istek": istek})
                    continue
                _, o, kamera, hazir, i, kur = is_
                lg, _, ms = self.m.km.karar(o, kur.S)
                p = np.asarray(K.p_secim(lg)[0], float)
            except Exception as e:  # noqa
                self.hata = repr(e)
                return
            t = time.perf_counter()
            self.kayit.append({"f": i, "kareden_karara_ms": round((t - kamera) * 1000.0, 1), "ozetten_karara_ms": round((t - hazir) * 1000.0, 1), "model_ms": round(ms["toplam_ms"], 1),
                               "ozet_tok": ms["ozet_tok"], "turler": kur.turler, "p": [round(float(v), 5) for v in p], "ozet": o})
            with self.kos:
                for d in self.degisim[-1:]:
                    d.setdefault("ilk_karar_ms", round(1000 * (t - d["_istek"]), 1))
                self.son, self.mesgul = (p, kur, i), False

    def bitir(self):
        with self.kos:
            self.dur = True
            self.kos.notify()
        self.th.join(30)
        for d in self.degisim:
            d.pop("_istek", None)
        if self.ekle:  # sonraki video yine ilk sozlesmeyle baslasin
            self.m.ilk = Kurulum(self.m.taban, self.m.tb, self.m.km, ilk=True)
        return {"karar": self.kayit, "bos_pencere": self.bos_n, "turler": self.ad, "duzen": self.m.duzen, "kip": "t1", "degisim": self.degisim, "hata": self.hata}
