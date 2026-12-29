# -*- coding: utf-8 -*-
"""Karar modelinin PC (PyTorch) karsiligi: OpenChoice v2 Compact, Qwen3.5-9B mimarisi, "suffix_nc" dikkat kipi.

Kart uzerindeki motorla (motor/karar_motoru.cpp) ayni GGUF dosyasini okur ve ayni hesabi yapar; amac hizli toplu calistirma
ve kucuk bir ek agirligin (LoRA) egitimidir. Agirliklar GGUF'taki duzeniyle kullanilir (deger basliklari "tiled" sirada,
norm agirliklari +1 eklenmis, A_log yerine -exp(A_log)), bu yuzden egitilen ek agirlik karttaki dosyaya dogrudan uyar.

Bir hesap = sabit onek (sistem istemi + saha sozlesmesi) + dallar (iz ozeti + soru). Onekin katman durumlari dallarca paylasilir.
  tam dikkat katmanlari (3, 7, ..., 31): onek + ozet nedensel, soru blogu kendi icinde cift yonlu;
  dogrusal dikkat katmanlari (GatedDeltaNet): her zaman nedensel; diziyi tek seferde ucgen sistem cozerek isler.
"""
import math
import os

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

HARF = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
EPS = 1e-6


# ------------------------------------------------------------------ GGUF okuma (nicemlenmis bloklar GPU'da acilir)
def _q4k(b):
    d, dm = b[:, 0:2].contiguous().view(torch.float16).float(), b[:, 2:4].contiguous().view(torch.float16).float()
    a, m, md = b[:, 4:8], b[:, 8:12], b[:, 12:16]
    sc = torch.cat([a & 0x3F, (md & 0x0F) | ((a >> 2) & 0x30)], 1).float()
    mn = torch.cat([m & 0x3F, (md >> 4) | ((m >> 2) & 0x30)], 1).float()
    q = b[:, 16:].reshape(-1, 4, 32)
    q = torch.stack([q & 0x0F, q >> 4], 2).reshape(-1, 8, 32).float()
    return ((d * sc)[:, :, None] * q - (dm * mn)[:, :, None]).reshape(-1, 256)


def _q6k(b):
    ql, qh = b[:, :128].reshape(-1, 2, 1, 64), b[:, 128:192].reshape(-1, 2, 1, 32)
    sc = b[:, 192:208].contiguous().view(torch.int8).float()
    d = b[:, 208:210].contiguous().view(torch.float16).float()
    ql = torch.cat([ql & 0x0F, ql >> 4], 2).reshape(-1, 8, 32)
    qh = torch.cat([(qh >> s) & 3 for s in (0, 2, 4, 6)], 2).reshape(-1, 8, 32)
    q = (ql | (qh << 4)).float() - 32.0
    return ((d * sc)[:, :, None] * q.reshape(-1, 16, 16)).reshape(-1, 256)


def _q8_0(b):
    return b[:, :2].contiguous().view(torch.float16).float() * b[:, 2:].contiguous().view(torch.int8).float()


COZ = {"Q4_K": (_q4k, 144), "Q6_K": (_q6k, 210), "Q8_0": (_q8_0, 34)}


def tensor_ac(t, cihaz, parca=1 << 18):
    """GGUFReader tensoru -> float32 matris [satir, sutun] (numpy sirasi)."""
    sekil = [int(x) for x in t.shape][::-1]
    ad = t.tensor_type.name
    ham = torch.from_numpy(np.array(t.data, copy=True).reshape(-1).view(np.uint8))
    if ad == "F32":
        return ham.view(torch.float32).to(cihaz).reshape(sekil)
    if ad == "F16":
        return ham.view(torch.float16).to(cihaz).float().reshape(sekil)
    f, n = COZ[ad]
    b = ham.reshape(-1, n).to(cihaz)
    return torch.cat([f(b[i:i + parca]) for i in range(0, len(b), parca)]).reshape(sekil)


# ------------------------------------------------------------------ yapi taslari
class Lin(torch.nn.Module):
    """Dondurulmus matris + istege bagli kucuk ek (LoRA): W x + olcek * B (A x)."""

    def __init__(self, w):
        super().__init__()
        self.register_buffer("w", w, persistent=False)
        self.A = self.B = None
        self.olcek = 1.0

    def ek_ac(self, r, alfa, tohum):
        g = torch.Generator().manual_seed(tohum)
        o, i = self.w.shape
        a = torch.empty(r, i).uniform_(-1.0 / math.sqrt(i), 1.0 / math.sqrt(i), generator=g)  # LoRA'nin yaygin baslangici
        self.A = torch.nn.Parameter(a.to(self.w.device))
        self.B = torch.nn.Parameter(torch.zeros(o, r, device=self.w.device))
        self.olcek = alfa / float(r)

    def forward(self, x):
        y = F.linear(x, self.w.to(x.dtype))
        if self.A is not None:
            y = y + F.linear(F.linear(x, self.A.to(x.dtype)), self.B.to(x.dtype)) * self.olcek
        return y


def rms(x, w):
    t = x.float()
    return (t * torch.rsqrt(t.pow(2).mean(-1, keepdim=True) + EPS) * w).to(x.dtype)


def l2(x):
    return x * torch.rsqrt(x.pow(2).sum(-1, keepdim=True) + EPS)


def dondur(x, cs):
    """Donel konum kodlamasi: her basligin ilk 64 boyutu doner, kalani aynen gecer."""
    c, s = cs
    a, b, k = x[..., :32], x[..., 32:64], x[..., 64:]
    return torch.cat([(a * c - b * s), (b * c + a * s), k], -1).to(x.dtype)


class Katman(torch.nn.Module):
    def __init__(self, i, al, dogrusal):
        super().__init__()
        self.i, self.dogrusal = i, dogrusal
        p = "blk.%d." % i

        def nrm(ad):
            self.register_buffer(ad.replace(".", "_"), al(p + ad), persistent=False)
        nrm("attn_norm.weight"), nrm("post_attention_norm.weight" if al.var(p + "post_attention_norm.weight") else "ffn_norm.weight")
        self.pn = [b for n, b in self.named_buffers() if n in ("post_attention_norm_weight", "ffn_norm_weight")][0]
        self.gate, self.up, self.down = (Lin(al(p + "ffn_%s.weight" % x, 1)) for x in ("gate", "up", "down"))
        if dogrusal:
            if al.var(p + "attn_qkv_gate.weight"):
                w = al(p + "attn_qkv_gate.weight", 1)
                self.qkv, self.z = Lin(w[:8192]), Lin(w[8192:])
            else:
                self.qkv, self.z = Lin(al(p + "attn_qkv.weight", 1)), Lin(al(p + "attn_gate.weight", 1))
            if al.var(p + "ssm_beta_alpha.weight"):
                w = al(p + "ssm_beta_alpha.weight", 1)
                self.beta, self.alfa = Lin(w[:32]), Lin(w[32:])
            else:
                self.beta, self.alfa = Lin(al(p + "ssm_beta.weight", 1)), Lin(al(p + "ssm_alpha.weight", 1))
            self.out = Lin(al(p + "ssm_out.weight", 1))
            for ad, k in (("conv", "ssm_conv1d.weight"), ("dt", "ssm_dt.bias"), ("a", "ssm_a"), ("sn", "ssm_norm.weight")):
                self.register_buffer(ad, al(p + k), persistent=False)
        else:
            self.q, self.k, self.v, self.o = (Lin(al(p + "attn_%s.weight" % x, 1)) for x in ("q", "k", "v", "output"))
            self.register_buffer("qn", al(p + "attn_q_norm.weight"), persistent=False)
            self.register_buffer("kn", al(p + "attn_k_norm.weight"), persistent=False)

    # -- tam dikkat
    def dikkat(self, x, durum, cs, maske):
        B, T, _ = x.shape
        q, kapi = self.q(x).view(B, T, 16, 512).split(256, -1)
        q = dondur(rms(q.float(), self.qn).transpose(1, 2), cs).to(x.dtype)
        k = dondur(rms(self.k(x).float().view(B, T, 4, 256), self.kn).transpose(1, 2), cs).to(x.dtype)
        v = self.v(x).view(B, T, 4, 256).transpose(1, 2)
        if durum is not None:
            k = torch.cat([durum[0].expand(B, -1, -1, -1), k], 2)
            v = torch.cat([durum[1].expand(B, -1, -1, -1), v], 2)
        a = F.scaled_dot_product_attention(q, k.repeat_interleave(4, 1), v.repeat_interleave(4, 1), attn_mask=maske,
                                           is_causal=maske is None)
        a = a.transpose(1, 2).reshape(B, T, 4096) * torch.sigmoid(kapi.reshape(B, T, 4096))
        return self.o(a), (k, v)

    # -- dogrusal dikkat (gated delta net)
    def delta(self, x, durum, durum_iste, blok=128):
        """Uzun dizi bloklara bolunur; her blok bir oncekinin durumundan surer (sonuc ayni, bellek kucuk)."""
        T, L = x.shape[1], []
        if T <= blok + blok // 2:
            return self._delta(x, durum, durum_iste)
        for a in range(0, T, blok):
            o, durum = self._delta(x[:, a:a + blok], durum, durum_iste or a + blok < T)
            L.append(o)
        return torch.cat(L, 1), durum

    def _delta(self, x, durum, durum_iste):
        B, T, _ = x.shape
        qkv, z = self.qkv(x), self.z(x)
        on = durum[0].expand(B, -1, -1) if durum is not None else qkv.new_zeros(B, 3, 8192)
        c = torch.cat([on, qkv], 1)
        cf = c.float()
        y = F.silu(sum(cf[:, j:T + j] * self.conv[:, j] for j in range(4)))
        q, k, v = y.split([2048, 2048, 4096], -1)
        q, k = (l2(t.reshape(B, T, 16, 128)).transpose(1, 2).repeat(1, 2, 1, 1) for t in (q, k))
        v = v.reshape(B, T, 32, 128).transpose(1, 2)
        b = torch.sigmoid(self.beta(x).float()).transpose(1, 2)[..., None]
        G = (F.softplus(self.alfa(x).float() + self.dt) * self.a).transpose(1, 2).cumsum(-1)
        E = torch.exp((G[..., :, None] - G[..., None, :]).clamp(max=0.0)).tril()
        eG = torch.exp(G)[..., None]
        S0 = durum[1] if durum is not None else None
        r = b * v if S0 is None else b * (v - eG * (k @ S0))
        kt = k.transpose(-1, -2)
        U = torch.linalg.solve_triangular(b * (k @ kt) * E, r, upper=False, unitriangular=True)
        o = ((q @ kt) * E) @ U
        if S0 is not None:
            o = o + eG * (q @ S0)
        o = (rms(o.transpose(1, 2) * 128 ** -0.5, self.sn) * F.silu(z.float().view(B, T, 32, 128))).to(x.dtype)
        yeni = None
        if durum_iste:
            S = (k * torch.exp(G[..., -1:] - G)[..., None]).transpose(-1, -2) @ U
            yeni = (c[:, -3:], S if S0 is None else S + eG[..., -1:, :] * S0)
        return self.out(o.reshape(B, T, 4096)), yeni

    def forward(self, x, durum, cs, maske, durum_iste=False, tur=torch.bfloat16):
        """x: float32 artik akis; matris carpimlari tur ile yapilir."""
        h = rms(x, self.attn_norm_weight).to(tur)
        a, yeni = self.delta(h, durum, durum_iste) if self.dogrusal else self.dikkat(h, durum, cs, maske)
        x = x + a.float()
        h = rms(x, self.pn).to(tur)
        return x + self.down((F.silu(self.gate(h).float()) * self.up(h).float()).to(tur)).float(), yeni


# ------------------------------------------------------------------ model
class KararModeli(torch.nn.Module):
    """tur: matris carpimlarinin turu (torch.float16 kart ile ayni; torch.bfloat16 egitim; torch.float32 denetim)."""

    def __init__(self, gguf_yolu, belirtec_yolu, cihaz="cuda", tur=torch.bfloat16, agirlik_turu=None, sessiz=True):
        super().__init__()
        import gguf
        from tokenizers import Tokenizer
        self.cihaz, self.tur = torch.device(cihaz), tur
        at = agirlik_turu or (tur if tur in (torch.bfloat16, torch.float16) else torch.float16)
        self.tk = Tokenizer.from_file(belirtec_yolu)
        R = gguf.GGUFReader(os.path.expanduser(gguf_yolu))
        self.T = {t.name: t for t in R.tensors}
        self.alan = R.fields
        kullan = set()

        def al(ad, matris=0):
            kullan.add(ad)
            w = tensor_ac(self.T[ad], self.cihaz)
            return w.to(at) if matris else w
        al.var = lambda ad: ad in self.T
        n = 1 + max(int(a.split(".")[1]) for a in self.T if a.startswith("blk."))
        self.katman = torch.nn.ModuleList(
            [Katman(i, al, ("blk.%d.ssm_conv1d.weight" % i) in self.T) for i in range(n)
             if ("blk.%d.nextn.eh_proj.weight" % i) not in self.T])
        self.register_buffer("cn", al("output_norm.weight"), persistent=False)
        self.harf_id = [self.tek(h) for h in HARF]
        # sozluk ve cikis matrisi: yalnizca gereken satirlar acilir (GPU bellegi icin)
        self._sozluk = self.T["token_embd.weight"]
        self._sozluk_onbellek = {}
        self.register_buffer("cikis", self._satirlar(self.T["output.weight"], self.harf_id), persistent=False)
        kullan |= {"token_embd.weight", "output.weight"}
        self.kullanilmayan = sorted(set(self.T) - kullan)
        if self.kullanilmayan and not sessiz:
            print("kullanilmayan tensorler:", self.kullanilmayan[:12], len(self.kullanilmayan))
        fr = 1.0 / (1e7 ** (torch.arange(0, 64, 2, dtype=torch.float64) / 64.0))
        self.register_buffer("fr", fr.to(self.cihaz), persistent=False)

    # -- belirtecler
    def belirtec(self, s):
        return self.tk.encode(s, add_special_tokens=False).ids

    def tek(self, h):
        t = self.belirtec(h)
        assert len(t) == 1, h
        return t[0]

    def _satirlar(self, t, idx):
        ad = t.tensor_type.name
        en = int(t.shape[0])
        d = t.data.reshape(int(t.shape[1]), -1)[np.asarray(idx)]
        ham = torch.from_numpy(np.array(d, copy=True).reshape(-1).view(np.uint8)).to(self.cihaz)
        if ad in COZ:
            f, n = COZ[ad]
            return f(ham.reshape(-1, n)).reshape(len(idx), en)
        return ham.view({"F32": torch.float32, "F16": torch.float16}[ad]).float().reshape(len(idx), en)

    def gom(self, ids):
        """ids: [B, T] uzun tamsayi (cpu) -> [B, T, 4096]. Satirlar istendikce acilir ve saklanir."""
        u, ters = torch.unique(ids, return_inverse=True)
        eksik = [int(i) for i in u if int(i) not in self._sozluk_onbellek]
        if eksik:
            for i, r in zip(eksik, self._satirlar(self._sozluk, eksik)):
                self._sozluk_onbellek[i] = r
        return torch.stack([self._sozluk_onbellek[int(i)] for i in u])[ters.to(self.cihaz)]

    def _cs(self, bas, T):
        a = torch.arange(bas, bas + T, device=self.cihaz, dtype=torch.float64)[:, None] * self.fr
        return a.cos().float(), a.sin().float()

    # -- sabit onek: katman durumlari
    def onek(self, ids):
        x = self.gom(torch.tensor([ids]))
        cs = self._cs(0, len(ids))
        D = []
        for k in self.katman:
            x, d = k(x, None, cs, None, True, self.tur)
            D.append(d)
        return D, len(ids)

    def _dal_hazirla(self, dallar, P):
        """dallar: [(ozet_ids, soru_ids)] -> gomme, uzunluklar, dikkat maskesi [B, 1, T, P + T]"""
        uz = [len(o) + len(s) for o, s in dallar]
        T, B = max(uz), len(dallar)
        ids = torch.zeros(B, T, dtype=torch.long)
        no = torch.tensor([len(o) for o, _ in dallar], device=self.cihaz)[:, None]
        L = torch.tensor(uz, device=self.cihaz)[:, None]
        for i, (o, s) in enumerate(dallar):
            ids[i, :uz[i]] = torch.tensor(list(o) + list(s))
        j = torch.arange(T, device=self.cihaz)[None]
        gecerli, soruda = j < L, (j >= no) & (j < L)
        m = (j[..., None, :] <= j[..., :, None]) | (soruda[:, :, None] & soruda[:, None, :])
        m = m & gecerli[:, None, :]
        maske = torch.cat([torch.ones(B, T, P, dtype=torch.bool, device=self.cihaz), m], 2)[:, None]
        return self.gom(ids), L[:, 0], maske

    def _son(self, x, L):
        h = rms(x[torch.arange(len(L), device=self.cihaz), L - 1].float(), self.cn)
        return h @ self.cikis.T  # [B, 26] harf logitleri

    def dal(self, onek_durumu, dallar):
        """Hazir onek ile dallarin harf logitleri [B, 26]."""
        D, P = onek_durumu
        x, L, maske = self._dal_hazirla(dallar, P)
        cs = self._cs(P, x.shape[1])
        for k, d in zip(self.katman, D):
            x, _ = k(x, d, cs, maske, False, self.tur)
        return self._son(x, L)

    def birlikte(self, onek_ids, dallar, ilk_ek=0, grup=2):
        """Egitim gecisi: onek ve dallar katman katman birlikte islenir, turev onekten de gecer. ilk_ek: ek agirlik tasiyan ilk
        katman; oncesinde turev gerekmez. grup: dallar uzunluga gore bu kadar partiye bolunur (dolgu israfini azaltir)."""
        P, n = len(onek_ids), len(dallar)
        sira = sorted(range(n), key=lambda i: len(dallar[i][0]) + len(dallar[i][1]))
        G = [g.tolist() for g in np.array_split(np.array(sira), min(grup, n))]
        xo = self.gom(torch.tensor([list(onek_ids)]))
        H = [self._dal_hazirla([dallar[i] for i in g], P) for g in G]
        X = [h[0] for h in H]
        co, cd = self._cs(0, P), [self._cs(P, x.shape[1]) for x in X]

        def adim(k, xo, *X):
            xo2, d = k(xo, None, co, None, True, self.tur)
            return (xo2,) + tuple(k(x, d, c, h[2], False, self.tur)[0] for x, c, h in zip(X, cd, H))
        for i, k in enumerate(self.katman):
            if i < ilk_ek:
                with torch.no_grad():
                    xo, *X = adim(k, xo, *X)
            else:
                xo, *X = checkpoint(adim, k, xo, *X, use_reentrant=False)
        y = torch.cat([self._son(x, h[1]) for x, h in zip(X, H)])
        return y[torch.tensor(np.argsort(np.concatenate(G)), device=self.cihaz)]

    # -- ek agirlik
    def ek_ac(self, r=16, alfa=32, katmanlar=range(8, 32), hedef=("gate", "up", "down"), tohum=0):
        P = []
        for i in katmanlar:
            for h in hedef:
                m = getattr(self.katman[i], h, None)
                if isinstance(m, Lin):
                    m.ek_ac(r, alfa, tohum * 1000 + i * 16 + len(P) % 16)
                    P += [m.A, m.B]
        return P

    def ek_adlari(self):
        """GGUF tensor adi -> Lin (ek dosyasi ve karttaki motor icin)."""
        ad = {"gate": "ffn_gate", "up": "ffn_up", "down": "ffn_down", "q": "attn_q", "k": "attn_k", "v": "attn_v", "o": "attn_output",
              "qkv": "attn_qkv", "z": "attn_gate", "out": "ssm_out"}
        return {"blk.%d.%s.weight" % (k.i, g): getattr(k, y) for k in self.katman for y, g in ad.items() if isinstance(getattr(k, y, None), Lin)}

    def ek_kaydet(self, yol, bilgi=None):
        from safetensors.torch import save_file
        d, o = {}, {}
        for ad, m in self.ek_adlari().items():
            if m.A is not None:
                d[ad + ".A"], d[ad + ".B"] = m.A.detach().cpu().contiguous(), (m.B.detach() * m.olcek).cpu().contiguous()
        o.update({k: str(v) for k, v in (bilgi or {}).items()})
        save_file(d, yol, metadata=o)

    def ek_yukle(self, yol):
        from safetensors.torch import load_file
        d = load_file(yol, device=str(self.cihaz))
        M = self.ek_adlari()
        for ad in {k[:-2] for k in d}:
            m = M[ad]
            m.A, m.B, m.olcek = torch.nn.Parameter(d[ad + ".A"].float()), torch.nn.Parameter(d[ad + ".B"].float()), 1.0
        return sorted({k[:-2] for k in d})
