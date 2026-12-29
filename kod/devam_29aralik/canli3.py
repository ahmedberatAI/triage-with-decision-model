# -*- coding: utf-8 -*-
"""Kartta onerilen duzen (raporun "is bolumu"): kurulumda bilinen turler yazilan kurallarda, her karede; kurali olmayan (sonradan eklenen) turler
karar modelinde, 1,5 s'de bir. Kuralsiz tur yokken model hic calismaz. Sozlesme calisirken degistirilebilir: yeni sabit onek isci is parcaciginda
islenir, kurallar bu sirada her karede surer. ds_dump.py degismez; ds_dump3.py bu siniflari canli2'nin yerine koyar (--decision sc).

Ortam degiskenleri: MODELSIZ=1: karar modeli hic yuklenmez (yalniz yazilan kurallar). EKLE=<sozlesme adi>@<saniye>: o saniyede yeni sozlesmeye gecilir.
DEGISIM=<saniye>: bu aralikla sozlesmeye sirayla kavram.py'deki cumlelerden biri eklenir (degistirme suresinin olculmesi)."""
import json
import os
import threading
import time

import numpy as np

import canli2 as L2
import features as F
import karar as K
import kurallar_c as KC
import ozet2 as Z

P0, E_KURAL, E_MODEL = 1.5, 0.39, 0.60  # ritim; etiketsiz esikler (kurallar/son_esikler.json: C, S30)


def lo(e):
    return float(np.log(e / (1 - e)))


class Kurulum(object):
    """Bir sozlesmenin modele hazirlanmis hali; degistirilmez, butun olarak takas edilir."""

    def __init__(self, s, kural, km):
        self.turler = list(s["alerts"])
        self.kuralsiz = [i for i, t in enumerate(self.turler) if not (kural["alerts"].get(t) or {}).get("any")]
        self.S, self.onek_tok, self.onek_ms = None, 0, 0.0
        if km is not None and self.kuralsiz:
            onek, soru = K.eski_duzen(K.onek_metni2(s, P0))
            km.onek(onek)
            self.onek_tok, self.onek_ms = km.onek_tok, km.onek_ms
            self.S = km.sorular([soru], len(self.turler) + 1)


class Motor3(object):
    def __init__(self, gguf, dataset, ek=None, ag=None, katsayi=None, sozlesme=None, kural=None, esik=None):
        with open(os.path.expanduser(kural), encoding="utf-8") as f:
            self.kural = json.load(f)
        self.duzen, self.taban = "od eski", K.sozlesme_yukle(sozlesme or dataset)
        self.km = None if os.environ.get("MODELSIZ") == "1" else K.KararMotoru(gguf, yari=1)
        if self.km is not None:  # isinma: ilk cagrilar GPU cekirdeklerini yukler
            z = dict(self.taban, alerts=dict(self.taban["alerts"], warmup="nothing; this entry is only used while the system starts"))
            k = Kurulum(z, self.kural, self.km)
            for _ in range(2):
                self.km.karar("Nobody is in view.", k.S)
        self.ilk = Kurulum(self.taban, self.kural, self.km)
        self.onek_tok, self.onek_ms = self.ilk.onek_tok, self.ilk.onek_ms

    def kapat(self):
        if self.km is not None:
            self.km.close()


class Karar3(object):
    def __init__(self, motor, fps, _kip=None, gecikme_kare=3):
        self.m, self.fps = motor, float(fps)
        self.oz, self.fx = Z.yeni(fps, P0), F.FeatureExtractor(fps=fps)
        self.kt = [t for t in motor.kural["alerts"] if (motor.kural["alerts"][t] or {}).get("any") and t in motor.taban["alerts"]]  # kurali olan turler
        self.ka = KC.KuralAkisi(motor.kural, self.kt, fps)
        self.ad = list(self.kt)  # cikti tur listesi: once kurallilar, sonra eklenenler
        self.adim, self.gec_ms = max(int(round(fps * P0)), 1), gecikme_kare * 1000.0 / fps
        self.kur, self.son, self.n, self.son_pencere, self.bos_n = motor.ilk, None, 0, -1, 0
        self.is_, self.mesgul, self.dur, self.kayit, self.degisim, self.hata = None, False, False, [], [], None
        e = os.environ.get("EKLE", "")
        self.ekle = (K.sozlesme_yukle(e.split("@")[0]), int(round(float(e.split("@")[1]) * fps))) if e else None
        self.her = int(round(float(os.environ.get("DEGISIM", "0")) * fps))
        if self.ekle or self.her:  # her video taban sozlesmeyle baslar
            self.sira = getattr(motor, "sira", 0)
        self.kos = threading.Condition()
        self.th = threading.Thread(target=self._isci, daemon=True)
        self.th.start()

    def _kavram(self):
        from kavram import KAVRAM
        L = [d for q in KAVRAM for d in (q[1], q[2])]
        t, c = L[self.m.__dict__.setdefault("sira", 0) % len(L)]
        self.m.sira += 1
        return dict(self.m.taban, alerts=dict(self.m.taban["alerts"], **{t: c}))

    def _numara(self, t):
        if t not in self.ad:
            self.ad.append(t)
        return self.ad.index(t)

    def step(self, rec):
        t0 = time.perf_counter()
        i, self.n = self.n, self.n + 1
        kamera = t0 - rec.get("pl_ms", 0.0) / 1000.0
        self.oz.update(rec)
        f = self.ka.step(self.fx.update(rec), KC.sinif_guvenleri([rec])[0])
        f = L2.kaydir(f, lo(E_KURAL))
        with self.kos:
            q, kur = self.son, self.kur
            if self.ekle and i == self.ekle[1]:
                self.istek = (self.ekle[0], t0, i)
            elif self.her and i % self.her == self.her // 2 and getattr(self, "istek", None) is None:
                self.istek = (self._kavram(), t0, i)
            if getattr(self, "istek", None) is not None and not self.mesgul:  # sozlesme degisikligi kararin onune gecer
                self.mesgul, self.is_, self.istek = True, ("sozlesme",) + self.istek, None
                self.kos.notify()
        j = int(f.argmax())
        s, t, kf = float(f[j]), j, -1
        if q is not None:
            p, kf = np.asarray(q[0], float), q[2]
            a = int(p[1:].argmax())
            if a in q[1].kuralsiz:
                y = float(L2.kaydir(1.0 - p[0], lo(E_MODEL)))
                if y > s:
                    s, t = y, self._numara(q[1].turler[a])
        if kur.kuralsiz and self.m.km is not None and not self.mesgul and rec.get("pl_ms", 0.0) <= self.gec_ms and (self.son_pencere < 0 or i - self.son_pencere >= self.adim) and i + 1 >= self.adim:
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
        return {"score": round(s, 5), "tur": t, "cat": t + 1 if s >= 0.5 else 0, "kf": kf, "lat_ms": round((time.perf_counter() - t0) * 1000.0, 3)}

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
                    b = time.perf_counter()
                    k = Kurulum(s, self.m.kural, self.m.km)
                    z = time.perf_counter()
                    with self.kos:
                        self.kur, self.son, self.son_pencere, self.mesgul = k, None, -1, False
                        self.degisim.append({"kare": kare, "tur": k.turler[-1], "bekleme_ms": round(1000 * (b - istek), 1), "onek_tok": k.onek_tok, "onek_ms": round(k.onek_ms, 1),
                                             "hazir_ms": round(1000 * (z - istek), 1), "_istek": istek})
                    continue
                _, o, kamera, hazir, i, kur = is_
                lg, _, ms = self.m.km.karar(o, kur.S)
                p = K.p_secim(lg)[0]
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
        if self.ekle or self.her:  # sonraki video yine taban sozlesmeyle baslasin
            self.m.ilk = Kurulum(self.m.taban, self.m.kural, self.m.km)
        return {"karar": self.kayit, "bos_pencere": self.bos_n, "turler": self.ad, "duzen": self.m.duzen, "kip": "od", "degisim": self.degisim, "hata": self.hata}
