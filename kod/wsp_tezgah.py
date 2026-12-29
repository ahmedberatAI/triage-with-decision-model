# -*- coding: utf-8 -*-
"""WSP tezgahi (SW1): agirlik yazari (Claude Opus) icin olcum ve duzenleme araci. Etiket, video ya da skor okumaz.

  t = Tezgah(model); t.sozlesme("shanghaitech")
  p, h = t.sor(ozet, katmanlar=[12, 20])        # P(yok, turler...) ve katman cikislari (son belirtec)
  t.ekle("blk.20.ffn_down.weight", u, v, s)     # W += s * u v^T   (u: cikti boyutu, v: girdi boyutu)
  t.kaydet("duzen.npz"); t.geri(); t.uygula("duzen.npz")
Duzenlemeler rank-1 toplamlari olarak saklanir; model dosyasi hic degismez.
"""
import ctypes as ct
import os

import numpy as np

import karar as K

F32P = ct.POINTER(ct.c_float)


class Tezgah(K.KararMotoru):
    def __init__(self, gguf, n_ctx=4096, n_ubatch=512, n_seq=16, threads=4, verbose=0):
        yol = os.path.join(K.KOD, "motor", "libwsp.so")
        L = ct.CDLL(yol)
        L.wk_open.restype = ct.c_void_p
        L.wk_open.argtypes = [ct.c_char_p] + [ct.c_int] * 6
        i32p = ct.POINTER(ct.c_int32)
        L.kk_close.argtypes = [ct.c_void_p]
        L.kk_meta.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_char_p, ct.c_int]
        L.kk_tokenize.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int, i32p, ct.c_int]
        L.kk_prefix.argtypes = [ct.c_void_p, i32p, ct.c_int, ct.POINTER(ct.c_double)]
        L.kk_decide.argtypes = [ct.c_void_p, i32p, ct.c_int, i32p, i32p, ct.c_int, i32p, ct.c_int, ct.c_int, F32P, F32P, ct.POINTER(ct.c_double)]
        L.wk_dinle.argtypes = [ct.c_char_p]
        L.wk_dinle.restype = None
        L.wk_oku.argtypes = [ct.c_char_p, F32P, ct.c_int]
        L.wk_tensor.argtypes = [ct.c_void_p, ct.c_char_p, ct.POINTER(ct.c_int64)]
        L.wk_agirlik.argtypes = [ct.c_void_p, ct.c_char_p, F32P]
        L.wk_satir.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int64, F32P]
        L.wk_ekle.argtypes = [ct.c_void_p, ct.c_char_p, F32P, F32P, ct.c_float]
        L.wk_geri.argtypes = [ct.c_void_p]
        self.L, self.yari, self.sicaklik = L, 1, 1.0
        self.h = L.wk_open(os.path.expanduser(gguf).encode(), 99, n_ctx, n_ubatch, n_seq, threads, verbose)
        if not self.h:
            raise RuntimeError("model acilamadi: %s" % gguf)
        self.duzen, self._sz = [], None

    # --- sorma
    def sozlesme(self, ad_ya_da_sozluk):
        s = K.sozlesme_yukle(ad_ya_da_sozluk) if isinstance(ad_ya_da_sozluk, str) else ad_ya_da_sozluk
        self.turler, self._sz = list(s["alerts"]), s
        self.S = self.sorular([K.secim_metni(self.turler)], len(self.turler) + 1)
        self.onek(K.onek_metni(s))

    def sor(self, ozet, katmanlar=(), dugumler=()):
        """-> (P[yok, turler...], logitler, {ad: vektor}); 'l_out-i': i. katmanin cikisi, sorunun son belirtecinde"""
        ad = ["l_out-%d" % i for i in katmanlar] + list(dugumler)
        self.L.wk_dinle(";".join(ad).encode())
        lg, _, _ = self.karar(ozet, self.S)
        h, b = {}, (ct.c_float * 65536)()
        for a in ad:
            n = self.L.wk_oku(a.encode(), b, len(b))
            if n > 0:
                h[a] = np.ctypeslib.as_array(b)[:n].copy()
        self.L.wk_dinle(b"")
        return K.p_secim(lg)[0], lg[0], h

    # --- agirliklar
    def tensor(self, ad):
        ne = (ct.c_int64 * 2)()
        t = self.L.wk_tensor(self.h, ad.encode(), ne)
        return None if t < 0 else {"tur": {0: "F32", 1: "F16"}.get(t, "nicemli"), "girdi": ne[0], "cikti": ne[1]}

    def agirlik(self, ad):
        t = self.tensor(ad)
        W = np.zeros((t["cikti"], t["girdi"]), np.float32)
        if self.L.wk_agirlik(self.h, ad.encode(), W.ctypes.data_as(F32P)):
            raise RuntimeError("okunamadi: %s" % ad)
        return W

    def agirlik1(self, ad):
        """tek boyutlu tensor (or. norm)"""
        X = np.zeros((1, self.tensor(ad)["girdi"]), np.float32)
        if self.L.wk_agirlik(self.h, ad.encode(), X.ctypes.data_as(F32P)):
            raise RuntimeError("okunamadi: %s" % ad)
        return X[0]

    def satirlar(self, ad, S):
        n = self.tensor(ad)["girdi"]
        X = np.zeros((len(S), n), np.float32)
        for i, r in enumerate(S):
            if self.L.wk_satir(self.h, ad.encode(), int(r), X[i].ctypes.data_as(F32P)):
                raise RuntimeError("satir okunamadi: %s %d" % (ad, r))
        return X

    def ekle(self, ad, u, v, s=1.0, kaydet=True):
        t = self.tensor(ad)
        u, v = np.ascontiguousarray(u, np.float32).ravel(), np.ascontiguousarray(v, np.float32).ravel()
        assert t and len(u) == t["cikti"] and len(v) == t["girdi"] and np.isfinite(u).all() and np.isfinite(v).all(), (ad, t, len(u), len(v))
        r = self.L.wk_ekle(self.h, ad.encode(), u.ctypes.data_as(F32P), v.ctypes.data_as(F32P), float(s))
        if r:
            raise RuntimeError("duzenlenemedi (%d): %s" % (r, ad))
        if kaydet:
            self.duzen.append((ad, u.copy(), v.copy(), float(s)))

    def yenile(self):
        """Agirlik degisince sabit onek yeniden islenir."""
        self.onek(K.onek_metni(self._sz))

    def geri(self):
        n = self.L.wk_geri(self.h)
        self.duzen = []
        return n

    def kaydet(self, yol, **bilgi):
        d = {"ad": np.array([a for a, _, _, _ in self.duzen]), "s": np.array([s for _, _, _, s in self.duzen], np.float32)}
        for i, (_, u, v, _) in enumerate(self.duzen):
            d["u%d" % i], d["v%d" % i] = u, v
        np.savez_compressed(yol, bilgi=np.array(repr(bilgi)), **d)

    def uygula(self, yol):
        z = np.load(yol)
        for i, a in enumerate(z["ad"].tolist()):
            self.ekle(a, z["u%d" % i], z["v%d" % i], float(z["s"][i]))
        return len(self.duzen)
