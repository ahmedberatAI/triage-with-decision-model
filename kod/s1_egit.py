# -*- coding: utf-8 -*-
"""S1: karar modelinin kucuk ek agirliginin (LoRA) etiketsiz, sentetik pencerelerle egitimi. PC'de calisir (24 GB GPU).

  python s1_egit.py egit --adimlar adim_a.jsonl --dogrula adim_dog.jsonl --out ~/proje/egitim/s1 [--n 1200] [--biriktir 2] [--lr 1e-4]
  python s1_egit.py olc  --dogrula adim_dog.jsonl [--ek s1.safetensors] [--tur float16]     -> dogrulama kaybi ve isabeti
Egitim kaldigi yerden surer (<out>/durum.pt). Ek dosyasi: <out>/ek_<adim>.safetensors; en dusuk dogrulama kaybi: <out>/ek_en_iyi.safetensors
"""
import argparse
import json
import math
import os
import re
import time

import numpy as np
import torch

import karar as K
import pc_kos as P
import pc_model as M

ILK = 8  # ek agirlik tasiyan ilk katman
HEDEF = {"mlp": ("gate", "up", "down"), "hepsi": ("gate", "up", "down", "q", "k", "v", "o", "qkv", "z", "out")}  # ek agirlik tasiyan matrisler


def oku(yol):
    with open(os.path.expanduser(yol), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.endswith("}\n")]


def eski_duzen(onek):
    """Yeni onekten eski duzen (S0 bicimi): harfler sozlesmeden soruya tasinir -> (onek, soru metni)"""
    sz = re.findall(r"^[B-Z]\. (.+?): .+$", onek.split("Site contract:\n")[1].split("\n\nHow to read")[0], re.M)
    onek = onek.replace("Site contract:\nA. none of the alerts: no other entry applies.\n", "Site contract. Raise an alert only in these situations:\n")
    return re.sub(r"(?m)^[B-Z]\. (?=.+?: )", "- ", onek), K.secim_metni(sz)


def hazir(m, a, duzen="yeni"):
    """-> onek belirtecleri, dallar. yeni: olcum + kisa soru tek parca, butunuyle nedensel; eski: olcum nedensel, soru blogu cift yonlu"""
    if duzen == "yeni":
        return m.belirtec(a["onek"]), [(m.belirtec(d["o"] + K.SORU2), []) for d in a["dal"]]
    onek, soru = eski_duzen(a["onek"])
    q = m.belirtec(soru)
    return m.belirtec(onek), [(m.belirtec(d["o"] + "\n</state>\n\n"), q) for d in a["dal"]]


def kayip(lg, dal):
    """Yalnizca secenek harfleri uzerinde capraz entropi (hedef: olasilik dagilimi) -> [B]"""
    out = []
    for j, d in enumerate(dal):
        h = torch.tensor(d["h"], device=lg.device, dtype=torch.float32)
        out.append(-(h / h.sum() * torch.log_softmax(lg[j, :len(d["h"])].float(), 0)).sum())
    return torch.stack(out)


@torch.no_grad()
def egitimsiz(m, x, o, D):
    """Koruma terimi icin: ayni istemde eki kapali (egitimsiz) modelin olasiliklari -> hedefler [B][K+1] ve ornek agirliklari.
    Egitimsiz modelin bilemeyecegi turlere (sayi siniri, algilayicinin goremedigi "gizli" turler) verdigi pay "uyari yok"a aktarilir;
    dogrusu bir sayi siniri asimi olan orneklerde ve izin iceren sozlesmelerde koruma uygulanmaz."""
    if "\nExplicitly allowed at this site: " in x["onek"]:  # S4'te bu denetim yanlis metni ariyordu, koruma izinli sozlesmelerde de uygulandi (24 Aralik 15.4x kaydi)
        return None, None
    ek = [q for q in m.ek_adlari().values() if q.A is not None]
    es = [q.olcek for q in ek]
    for q in ek:
        q.olcek = 0.0
    try:
        lg = m.birlikte(o, D, 99)
    finally:
        for q, v in zip(ek, es):
            q.olcek = v
    disi = [j + 1 for j, t in enumerate(x["tur"]) if t.startswith("sayi") or t == "gizli"]
    P0, ag = [], []
    for j, d in enumerate(x["dal"]):
        p = torch.softmax(lg[j, :len(d["h"])].float(), 0)
        if disi:
            p[0] = p[0] + p[disi].sum()
            p[disi] = 0
        P0.append(p)
        ag.append(0.0 if d["e"].startswith("sayi") else 1.0)
    return P0, torch.tensor(ag, device=lg.device)


@torch.no_grad()
def olc(m, A, duzen="yeni", ayrinti=False):
    """-> dogrulama ozeti. Uyari karari: 1 - P(uyari yok) >= 0.5; tur: en olasi uyari."""
    L, S = [], []
    for a in A:
        o, D = hazir(m, a, duzen)
        lg = m.birlikte(o, D, 99)
        L += kayip(lg, a["dal"]).tolist()
        for j, d in enumerate(a["dal"]):
            h = np.array(d["h"])
            p = torch.softmax(lg[j, :len(h)].float(), 0).cpu().numpy()
            S.append((d["e"], bool(h.argmax() == p.argmax()), h[0] < 0.5, 1 - p[0], bool(h[1:].argmax() == p[1:].argmax())))
    x, y = np.array([s[3] for s in S]), np.array([s[2] for s in S])
    sira = np.argsort(np.argsort(x))
    poz, neg = [s for s in S if s[2]], [s for s in S if not s[2]]
    e01 = np.sort(x[~y])[int(0.99 * (~y).sum())]
    r = {"kayip": float(np.mean(L)), "isabet": float(np.mean([s[1] for s in S])), "auc": float((sira[y].sum() - y.sum() * (y.sum() - 1) / 2.0) / max(y.sum() * (~y).sum(), 1)),
         "yakalama": float((x[y] >= 0.5).mean()), "yanlis": float((x[~y] >= 0.5).mean()), "tur": float(np.mean([s[4] for s in poz])), "yak_yanlis1": float((x[y] > e01).mean()),
         "dis_yanlis": float(np.mean([s[3] >= 0.5 for s in neg if s[0] == "dis"] or [0]))}
    if ayrinti:
        r["n"] = len(S)
        r["turler"] = {t: [sum(1 for s in poz if s[0] == t), round(float(np.mean([s[3] >= 0.5 for s in poz if s[0] == t])), 2), round(float(np.mean([s[4] for s in poz if s[0] == t])), 2)] for t in sorted({s[0] for s in poz})}
    return r


def yaz(r):
    return " ".join("%s %.3f" % (k, v) for k, v in r.items() if isinstance(v, float))


def egit(a):
    out = os.path.expanduser(a.out)
    os.makedirs(out, exist_ok=True)
    gun = open(os.path.join(out, "gunluk.txt"), "a", encoding="utf-8")

    def log(s):
        s = time.strftime("%H:%M:%S ") + s
        print(s, flush=True)
        gun.write(s + "\n")
        gun.flush()
    A, V = oku(a.adimlar), oku(a.dogrula)[:a.dog_n]
    m = M.KararModeli(P.MODEL, os.path.expanduser(P.BELIRTEC), "cuda", torch.bfloat16)
    prm = m.ek_ac(a.r, 2 * a.r, range(ILK, 32), HEDEF[a.hedef], tohum=a.tohum)
    if a.basla and not os.path.exists(os.path.join(out, "durum.pt")):  # egitilmis bir ekten basla (dosyada B, olcegiyle carpilmis durur)
        from safetensors.torch import load_file
        d, n = load_file(os.path.expanduser(a.basla), device="cuda"), 0
        with torch.no_grad():
            for ad, x in m.ek_adlari().items():
                if x.A is not None:
                    x.A.copy_(d[ad + ".A"]), x.B.copy_(d[ad + ".B"] / x.olcek)
                    n += 1
        assert n * 2 == len(d), (n, len(d))
        log("baslangic eki: %s (%d matris)" % (a.basla, n))
    opt = torch.optim.AdamW(prm, lr=a.lr, betas=(0.9, 0.999), weight_decay=0.01)
    dy, i0, en = os.path.join(out, "durum.pt"), 0, 1e9
    if os.path.exists(dy):
        d = torch.load(dy, map_location="cuda", weights_only=False)
        with torch.no_grad():
            for p, q in zip(prm, d["prm"]):
                p.copy_(q)
        opt.load_state_dict(d["opt"])
        i0, en = d["i"], d["en"]
        log("kaldigi yerden: adim %d" % i0)
    log("adim havuzu %d, dogrulama %d ornek, parametre %.1f M, hedef %d adim" % (len(A), sum(len(x["dal"]) for x in V), sum(p.numel() for p in prm) / 1e6, a.n))
    if i0 == 0:
        log("egitimden once: " + yaz(olc(m, V, a.duzen)))
    guncel, son, kls, t0 = a.n // a.biriktir, [], [], time.time()

    def sakla(i):  # once diske tam yazilir, sonra eskisinin yerine gecer (ani kapanmaya karsi)
        torch.save({"prm": [p.detach().cpu() for p in prm], "opt": opt.state_dict(), "i": i, "en": en}, dy + ".yeni")
        with open(dy + ".yeni", "rb+") as f:
            os.fsync(f.fileno())
        os.replace(dy + ".yeni", dy)
    for i in range(i0, a.dur or a.n):
        u = i // a.biriktir
        oran = min((u + 1) / a.isinma, 1.0) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(u / float(max(guncel, 1)), 1.0))))
        for g in opt.param_groups:
            g["lr"] = a.lr * oran
        x = A[i % len(A)]
        o, D = hazir(m, x, a.duzen)
        P0, kg = egitimsiz(m, x, o, D) if a.koru else (None, None)
        lg = m.birlikte(o, D, ILK, 3)
        L = kayip(lg, x["dal"])
        w = torch.tensor([d.get("w", 1.0) for d in x["dal"]], device=L.device)
        if P0 is not None:  # L = (capraz entropi + koru * KL(egitimsiz || egitilen)) / (1 + koru); koru = 0 iken eski kayip
            kl = torch.stack([(p * (torch.log(p.clamp_min(1e-6)) - torch.log_softmax(lg[j, :len(p)].float(), 0))).sum() for j, p in enumerate(P0)])
            L = (L + a.koru * kg * kl) / (1 + a.koru * kg)
            kls.append(float((kl.detach() * kg).sum() / kg.sum().clamp_min(1)))
        L = (L * w).sum() / w.sum()
        (L / a.biriktir).backward()
        son.append(L.item())
        if (i + 1) % a.biriktir == 0:
            gn = float(torch.nn.utils.clip_grad_norm_(prm, 1.0))
            if math.isfinite(gn):
                opt.step()
            else:
                log("UYARI: sonsuz gradyan, adim atlandi (%d)" % i)
            opt.zero_grad(set_to_none=True)
        if (i + 1) % 20 == 0:
            log("adim %d kayip %.3f (son 100: %.3f) gradyan %.2f lr %.1e %.2f s/adim%s" % (i + 1, np.mean(son[-20:]), np.mean(son[-100:]), gn, a.lr * oran, (time.time() - t0) / (i + 1 - i0), " koruma KL %.3f" % np.mean(kls[-20:]) if kls else ""))
        if (i + 1) % a.aralik == 0 or i + 1 in (a.n, a.dur):
            t1 = time.time()
            r = olc(m, V, a.duzen)
            log("DOGRULAMA %d: %s" % (i + 1, yaz(r)))
            m.ek_kaydet(os.path.join(out, "ek_%d.safetensors" % (i + 1)), {"adim": i + 1, "r": a.r, "kayip": r["kayip"]})
            if r["kayip"] < en:
                en = r["kayip"]
                m.ek_kaydet(os.path.join(out, "ek_en_iyi.safetensors"), {"adim": i + 1, "r": a.r, "kayip": en})
            sakla(i + 1)
            t0 += time.time() - t1
        elif a.sakla and (i + 1) % a.sakla == 0 and (i + 1) % a.biriktir == 0:
            sakla(i + 1)
    log("BITTI")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    e, o = sp.add_parser("egit"), sp.add_parser("olc")
    for q in (e, o):
        q.add_argument("--dogrula", required=True)
        q.add_argument("--duzen", default="yeni", choices=["yeni", "eski"])
        q.add_argument("--dog-n", type=int, default=60, help="dogrulamada kullanilan adim (16'sar ornek) sayisi")
    e.add_argument("--adimlar", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--n", type=int, default=1200, help="ogrenme orani takviminin uzunlugu (adim)")
    e.add_argument("--dur", type=int, help="takvim bitmeden bu adimda dur (sonra ayni komutla surer)")
    e.add_argument("--biriktir", type=int, default=2)
    e.add_argument("--lr", type=float, default=1e-4)
    e.add_argument("--isinma", type=int, default=25)
    e.add_argument("--r", type=int, default=16)
    e.add_argument("--hedef", default="mlp", choices=sorted(HEDEF))
    e.add_argument("--aralik", type=int, default=200)
    e.add_argument("--sakla", type=int, default=0, help="dogrulama yapmadan ara kayit (adim); sonucu degistirmez")
    e.add_argument("--tohum", type=int, default=0)
    e.add_argument("--basla", help="egitimin baslayacagi ek dosyasi (yoksa sifirdan)")
    e.add_argument("--koru", type=float, default=0.0, help="egitimsiz modele bagli kalma agirligi (KL)")
    o.add_argument("--ek")
    o.add_argument("--tur", default="float16")
    a = ap.parse_args()
    if a.k == "egit":
        egit(a)
    else:
        m = M.KararModeli(P.MODEL, os.path.expanduser(P.BELIRTEC), "cuda", getattr(torch, a.tur))
        if a.ek:
            m.ek_yukle(os.path.expanduser(a.ek))
        r = olc(m, oku(a.dogrula)[:a.dog_n], a.duzen, True)
        print(yaz(r))
        for t, v in r["turler"].items():
            print("  %-36s n %3d yakalama %.2f tur %.2f" % (t, *v))
