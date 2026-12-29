# -*- coding: utf-8 -*-
"""Canli S0: karar modeli kural katmaninin yerinde. ds_dump.py --canli --decision s0 ile kullanilir.

GPU sirayla kullanilir: model karar verirken algilayicinin isleri bekler, karar bitince hat biriken kareleri hizla isler.
Yeni pencere ancak (1) model bosken, (2) son pencereden en az 1 s sonra ve (3) hat kameraya yetistiginde (gecikme <= 3 kare)
kesilir; boylece gecikme birikmez ve karar en guncel kareyle biten 1 s'lik ozete dayanir. Karar gelene kadar son karar tutulur.
Ozetler cevrimdisi yolla ayni koddan uretilir. SurecMotor modeli ayri surecte calistirir (karsilastirma icin; GPU zamani
surucu tarafindan bolundugu icin karar daha uzun surer).
"""
import json
import os
import subprocess
import sys
import threading
import time

import karar as K
import ozet as O
import ozet_p as OP


class Motor(object):
    """Model + sabit onek; butun videolar icin bir kez yuklenir."""

    def __init__(self, gguf, dataset, duzen):
        s = K.sozlesme_yukle(dataset)
        self.turler, self.duzen = list(s["alerts"]), duzen
        self.km = K.KararMotoru(gguf)
        self.km.onek(K.onek_metni(s))
        self.onek_tok, self.onek_ms = self.km.onek_tok, self.km.onek_ms
        self.S = (self.km.sorular([K.secim_metni(self.turler)], len(self.turler) + 1) if duzen == "secim"
                  else self.km.sorular([K.soru_metni(t) for t in self.turler]))
        for _ in range(2):  # isinma: ilk cagrilar GPU cekirdeklerini yukledigi icin yavastir
            self.karar('{"people": 0, "objects": []}')

    def karar(self, ozet):
        lg, _, ms = self.km.karar(ozet, self.S)
        p = K.p_secim(lg, self.km.sicaklik)[0][1:] if self.duzen == "secim" else K.p_evet(lg, self.km.sicaklik)
        return [round(float(v), 5) for v in p], ms

    def kapat(self):
        self.km.close()


class SurecMotor(object):
    """Ayni arayuz; model ayri bir surecte (karar hizmeti). Istek ve yanit birer JSON satiridir."""

    def __init__(self, gguf, dataset, duzen):
        self.s = subprocess.Popen([sys.executable, os.path.abspath(__file__), gguf, dataset, duzen],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        d = self._oku()
        self.turler, self.duzen, self.onek_tok, self.onek_ms = d["turler"], duzen, d["onek_tok"], d["onek_ms"]

    def _oku(self):
        l = self.s.stdout.readline()
        if not l:
            raise RuntimeError("karar hizmeti kapandi (cikis %s)" % self.s.poll())
        return json.loads(l.decode("utf-8"))

    def karar(self, ozet):
        self.s.stdin.write((json.dumps({"ozet": ozet}) + "\n").encode("utf-8"))
        self.s.stdin.flush()
        d = self._oku()
        return d["p"], d["ms"]

    def kapat(self):
        self.s.stdin.close()
        self.s.wait(30)


def hizmet(gguf, dataset, duzen):
    cik = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)  # kutuphanelerin ekrana yazdiklari yanit kanalina karismasin
    m = Motor(gguf, dataset, duzen)
    print(json.dumps({"turler": m.turler, "onek_tok": m.onek_tok, "onek_ms": m.onek_ms}), file=cik, flush=True)
    for l in sys.stdin:
        p, ms = m.karar(json.loads(l)["ozet"])
        print(json.dumps({"p": p, "ms": ms}), file=cik, flush=True)
    m.kapat()


class S0Karar(object):
    def __init__(self, motor, fps, adim_s=1.0, gecikme_kare=3, tepe=False):
        self.m = motor
        self.oz = OP.OzetleyiciP(fps) if tepe else O.Ozetleyici(fps)  # tepe: S0-P'nin ozeti
        self.adim = max(int(round(fps * adim_s)), 1)
        self.gec_ms = gecikme_kare * 1000.0 / fps
        self.n = self.bos_n = 0
        self.son_pencere = -1
        self.sifir = [0.0] * len(motor.turler)
        self.son = (self.sifir, -1)
        self.bekleyen, self.mesgul, self.dur, self.kayit, self.hata = None, False, False, [], None
        self.kos = threading.Condition()
        self.th = threading.Thread(target=self._isci, daemon=True)
        self.th.start()

    def step(self, rec):
        t0 = time.perf_counter()
        self.oz.update(rec)
        i = self.n
        self.n += 1
        if i - self.son_pencere >= self.adim and not self.mesgul and rec.get("pl_ms", 0.0) <= self.gec_ms:
            self.son_pencere = i
            if self.oz.bos():  # izlenen bir sey yok: model calismaz
                self.bos_n += 1
                with self.kos:
                    self.son = (self.sifir, i)
            else:
                metin = self.oz.summary()
                with self.kos:
                    self.mesgul = True
                    self.bekleyen = (i, t0 - rec.get("pl_ms", 0.0) / 1000.0, t0, metin)
                    self.kos.notify()
        p, f = self.son
        s = max(p)
        return {"score": s, "cat": p.index(s) + 1 if s >= 0.5 else 0, "kf": f,
                "lat_ms": round((time.perf_counter() - t0) * 1000.0, 3)}

    def _isci(self):
        while True:
            with self.kos:
                while self.bekleyen is None and not self.dur:
                    self.kos.wait()
                if self.bekleyen is None:
                    return
                i, kamera, hazir, metin = self.bekleyen
                self.bekleyen = None
            try:
                p, ms = self.m.karar(metin)
            except Exception as e:  # noqa
                self.hata = repr(e)
                return  # mesgul kalir: yeni pencere gonderilmez, hata kayda gecer
            t = time.perf_counter()
            self.kayit.append({"f": i, "kareden_karara_ms": round((t - kamera) * 1000.0, 1), "ozetten_karara_ms": round((t - hazir) * 1000.0, 1),
                               "model_ms": round(ms["toplam_ms"], 1), "ozet_tok": ms["ozet_tok"], "p": p})
            with self.kos:
                if i > self.son[1]:
                    self.son = (p, i)
                self.mesgul = False

    def bitir(self):
        with self.kos:
            self.dur = True
            self.kos.notify()
        self.th.join(30)
        return {"karar": self.kayit, "bos_pencere": self.bos_n, "turler": self.m.turler, "duzen": self.m.duzen, "hata": self.hata}


if __name__ == "__main__":
    hizmet(*sys.argv[1:4])
