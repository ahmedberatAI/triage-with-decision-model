# -*- coding: utf-8 -*-
"""Karar modeli istemcisi (S0 / KD): libkarar.so + saha sozlesmesi + iz ozeti -> uyari turu basina P(evet).

Istem bicimi, modelin egitildigi "qev-labels-v2" bicimidir (OpenChoice v2 / elephant-1): durum once, soru sonra.
  [sistem][<state> sahne + sozlesme + okuma kilavuzu + "Observation now:"]  -> sabit onek, bir kez islenir
  [iz ozeti </state>]                                                        -> her kararda islenir
  [Question ... Options A. Yes B. No ...]                                    -> uyari turu basina bir soru
"""
import ctypes as ct
import math
import os
import re

import numpy as np

try:
    from . import common as C
except ImportError:
    import common as C

KOD = os.path.dirname(os.path.abspath(__file__))
SISTEM = ("Apply the question to the state. Choose exactly one of the listed options. "
          "Respond with only its uppercase letter, with no explanation or reasoning.")
BAS = "<|im_start|>system\n" + SISTEM + "<|im_end|>\n<|im_start|>user\n<state>\n"
SON = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
HARF = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def sozlesme_yukle(ad):
    d = C.load_json(os.path.join(KOD, "sozlesme", ad + ".json"))
    if "guide" not in d:
        with open(os.path.join(KOD, "sozlesme", "okuma_kilavuzu.txt"), encoding="utf-8") as f:
            d["guide"] = f.read().strip()
    return d


def onek_metni(s):
    satir = ["- %s: %s." % (k.replace("_", " "), v) for k, v in s["alerts"].items()]
    izin = s.get("allowed")
    return (BAS + "Site: " + s["scene"] + "\n\nSite contract. Raise an alert only in these situations:\n" +
            "\n".join(satir) + ("\nExplicitly allowed at this site: " + izin + "." if izin else "") +
            "\n\nHow to read the observation:\n" + s["guide"] + "\n\nObservation now:\n")


def soru_metni(tur, ters=False):
    ad = tur.replace("_", " ")
    sec = "A. No\nB. Yes" if ters else "A. Yes\nB. No"
    return ("Question: Does the observation show the \"%s\" alert of the site contract?\n\nOptions:\n%s\n\n"
            "Answer with one letter: A, B." % (ad, sec)) + SON


def secim_metni(turler, ters=False):
    """Tek soruluk duzen: butun turler tek secim sorusunda (hiz icin yedek duzen). ters: seceneklerin sirasi tersine."""
    ad = ["none of the alerts"] + [t.replace("_", " ") for t in turler]
    s = ["%s. %s" % (HARF[i], t) for i, t in enumerate(ad[::-1] if ters else ad)]
    return ("Question: Which alert of the site contract does the observation show?\n\nOptions:\n" + "\n".join(s) +
            "\n\nAnswer with one letter: " + ", ".join(HARF[:len(s)]) + ".") + SON


# ---- S1 duzeni: secenek harfleri sozlesmenin maddelerindedir (sabit onek); her kararda yalnizca olcum metni ve kisa soru islenir
SORU2 = "\n</state>\n\nQuestion: Which entry of the site contract applies to the observation? Answer with one letter." + SON


def onek_metni2(s, pencere_s=1.5, ek=""):
    """ek: okuma kilavuzuna eklenen satirlar (sahanin tipik degerleri, sinir denetimi aciklamasi)"""
    with open(os.path.join(KOD, "sozlesme", "okuma_kilavuzu%s.txt" % {"0": "", "1": "2", "2": "3"}[os.environ.get("OZET_SURUM", "1")]), encoding="utf-8") as f:  # surum: ozet2.SURUM
        kilavuz = f.read().strip().replace("{P}", "%g" % pencere_s)
    satir = ["A. none of the alerts: no other entry applies."] + ["%s. %s: %s." % (HARF[i + 1], k.replace("_", " "), v) for i, (k, v) in enumerate(s["alerts"].items())]
    izin = s.get("allowed")
    return (BAS + "Site: " + s["scene"] + "\n\nSite contract:\n" + "\n".join(satir) + ("\nExplicitly allowed at this site: " + izin + "." if izin else "") +
            "\n\nHow to read the observation:\n" + kilavuz + ("\n" + ek if ek else "") + "\n\nObservation now:\n")


def eski_duzen(onek):
    """onek_metni2 onekinden S0 bicimindeki duzen: harfler sozlesmeden soruya tasinir -> (onek, soru metni). S1 bu duzenle egitildi."""
    sz = re.findall(r"^[B-Z]\. (.+?): .+$", onek.split("Site contract:\n")[1].split("\n\nHow to read")[0], re.M)
    onek = onek.replace("Site contract:\nA. none of the alerts: no other entry applies.\n", "Site contract. Raise an alert only in these situations:\n")
    return re.sub(r"(?m)^[B-Z]\. (?=.+?: )", "- ", onek), secim_metni(sz)


class KararMotoru(object):
    def __init__(self, gguf, lib=None, ngl=99, n_ctx=4096, n_ubatch=512, n_seq=16, threads=4, verbose=0, yari=None, ek=None):
        """ek: egitilmis ek agirlik dosyasi (.gguf, ek_gguf.py); yalnizca yari=1 ile"""
        L = ct.CDLL(lib or os.path.join(KOD, "motor", "libkarar.so"))
        i32p = ct.POINTER(ct.c_int32)
        L.kk_open.restype = ct.c_void_p
        L.kk_open.argtypes = [ct.c_char_p] * 2 + [ct.c_int] * 7
        if yari is None:  # varsayilan: KK_YARI=1 ise matrisler bellekte FP16
            yari = int(os.environ.get("KK_YARI", "0"))
        self.yari = int(yari)
        L.kk_close.argtypes = [ct.c_void_p]
        L.kk_vocab.argtypes = [ct.c_void_p]
        L.kk_meta.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_char_p, ct.c_int]
        L.kk_tokenize.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int, i32p, ct.c_int]
        L.kk_prefix.argtypes = [ct.c_void_p, i32p, ct.c_int, ct.POINTER(ct.c_double)]
        L.kk_decide.argtypes = [ct.c_void_p, i32p, ct.c_int, i32p, i32p, ct.c_int, i32p, ct.c_int, ct.c_int,
                                ct.POINTER(ct.c_float), ct.POINTER(ct.c_float), ct.POINTER(ct.c_double)]
        self.L = L
        self.h = L.kk_open(os.path.expanduser(gguf).encode(), os.path.expanduser(ek or "").encode(), ngl, n_ctx, n_ubatch, n_seq, threads, verbose, self.yari)
        if not self.h:
            raise RuntimeError("model acilamadi: %s" % gguf)
        self.sicaklik = 1.0
        for mimari in ("qwen35", "qwen3"):
            v = self.meta("%s.decision.temperature.noul" % mimari)
            if v:
                self.sicaklik = float(v)
                break
        self.hazir = {}
        self.onek_ms = None
        self.onek_tok = 0

    def close(self):
        if self.h:
            self.L.kk_close(self.h)
            self.h = None

    def meta(self, key):
        b = ct.create_string_buffer(512)
        n = self.L.kk_meta(self.h, key.encode(), b, 512)
        return b.value.decode("utf-8", "replace") if n > 0 else None

    def tok(self, s):
        b = s.encode("utf-8")
        a = (ct.c_int32 * (len(b) + 16))()
        n = self.L.kk_tokenize(self.h, b, len(b), a, len(a))
        if n < 0:
            raise RuntimeError("belirtec hatasi")
        return list(a[:n])

    def onek(self, metin):
        t = self.tok(metin)
        ms = ct.c_double()
        r = self.L.kk_prefix(self.h, (ct.c_int32 * len(t))(*t), len(t), ct.byref(ms))
        if r:
            raise RuntimeError("onek hatasi %d" % r)
        self.onek_ms, self.onek_tok, self._onek_metin = ms.value, len(t), metin
        return t

    def sorular(self, metinler, harf_sayisi=2):
        """Soru metinlerini hazirlar (belirtecler + cevap harflerinin belirtec numaralari)."""
        T = [self.tok(m) for m in metinler]
        A = [self.tok(HARF[i]) for i in range(harf_sayisi)]
        if any(len(a) != 1 for a in A):
            raise RuntimeError("cevap harfi tek belirtec degil")
        duz = [x for t in T for x in t]
        return {"suf": (ct.c_int32 * len(duz))(*duz), "len": (ct.c_int32 * len(T))(*map(len, T)), "nq": len(T),
                "ans": (ct.c_int32 * (len(T) * harf_sayisi))(*([a[0] for a in A] * len(T))), "na": harf_sayisi,
                "tok": len(duz), "uz": [len(t) for t in T]}

    def karar(self, ozet, S, nedensel_soru=False):
        """-> (logitler [nq, na], logZ [nq], {ozet_ms, soru_ms, toplam_ms, ozet_tok, soru_tok})"""
        t = self.tok(ozet + "\n</state>\n\n")
        out = (ct.c_float * (S["nq"] * S["na"]))()
        lz = (ct.c_float * S["nq"])()
        ms = (ct.c_double * 3)()
        r = self.L.kk_decide(self.h, (ct.c_int32 * len(t))(*t), len(t), S["suf"], S["len"], S["nq"], S["ans"], S["na"],
                             int(bool(nedensel_soru)), out, lz, ms)
        if r:
            raise RuntimeError("karar hatasi %d" % r)
        return (np.ctypeslib.as_array(out).reshape(S["nq"], S["na"]).copy(), np.ctypeslib.as_array(lz).copy(),
                {"ozet_ms": ms[0], "soru_ms": ms[1], "toplam_ms": ms[2], "ozet_tok": len(t), "soru_tok": S["tok"]})

    def karar2(self, olcum, na):
        """S1 duzeni: olcum metni + kisa soru tek gecis, butunuyle nedensel -> (logit [na], sure ms, belirtec sayisi)"""
        t = self.tok(olcum + SORU2)
        if na not in self.hazir:
            A = [self.tok(HARF[i]) for i in range(na)]
            self.hazir[na] = (ct.c_int32 * na)(*[a[0] for a in A])
        out, ms = (ct.c_float * na)(), (ct.c_double * 3)()
        r = self.L.kk_decide(self.h, None, 0, (ct.c_int32 * len(t))(*t), (ct.c_int32 * 1)(len(t)), 1, self.hazir[na], na, 1, out, None, ms)
        if r:
            raise RuntimeError("karar hatasi %d" % r)
        return np.ctypeslib.as_array(out).copy(), ms[2], len(t)

    def sinir_denetimi(self, ozet, soru):
        """Parca parca belirteclemenin butun metinle ayni sonucu verdigini dogrular."""
        parca = self.tok(self._onek_metin) + self.tok(ozet + "\n</state>\n\n") + self.tok(soru)
        return parca == self.tok(self._onek_metin + ozet + "\n</state>\n\n" + soru)


def p_evet(logit, sicaklik=1.0, ters=False):
    d = (logit[:, 0] - logit[:, 1]) / sicaklik
    if ters:
        d = -d
    return 1.0 / (1.0 + np.exp(-d))


def p_secim(logit, sicaklik=1.0):
    z = logit / sicaklik
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)
