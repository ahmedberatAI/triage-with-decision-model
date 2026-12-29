# -*- coding: utf-8 -*-
"""OK kolu: kare tahmini agi (Liu ve ark. 2018'in yalin hali: 4 kareden 5.'yi tahmin eden U-Net; cekismeli kayip ve optik akis yok). Etiket okunmaz.
  python yaygin_rakipler.py oto_hepsi VIDEO_KOKU [KUME...]
Egitim: shanghaitech -> 330 olaysiz videodan, esik icin ayrilan 113'u disinda kalan 217'si (tek model); avenue ve ucsd -> iki kat (olaysiz kayit yalnizca
gormedigi modelle puanlanir, test videosunda iki modelin ortalamasi). Puan: 16 x 16 bloklarda en yuksek ortalama kare hatasi."""
import glob
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

import common as C
import yaygin_rakipler as Y

SHT = os.path.expanduser("~/proje/veri/sht_egitim")
B, KLIP, ADIM, YIGIN = 256, 6000, 6000, 8
NEFES = float(os.environ.get("OK_NEFES", "0"))  # adim basina bekleme (s): yalnizca isi icin, hesabi degistirmez


def blok(a, b):
    return nn.Sequential(nn.Conv2d(a, b, 3, padding=1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True), nn.Conv2d(b, b, 3, padding=1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True))


class UNet(nn.Module):
    def __init__(self, g=12, c=3, k=64):
        super().__init__()
        self.a = nn.ModuleList([blok(g, k), blok(k, 2 * k), blok(2 * k, 4 * k), blok(4 * k, 8 * k)])
        self.u = nn.ModuleList([nn.ConvTranspose2d(8 * k, 4 * k, 2, 2), nn.ConvTranspose2d(4 * k, 2 * k, 2, 2), nn.ConvTranspose2d(2 * k, k, 2, 2)])
        self.b = nn.ModuleList([blok(8 * k, 4 * k), blok(4 * k, 2 * k), blok(2 * k, k)])
        self.son = nn.Conv2d(k, c, 3, padding=1)

    def forward(self, x):
        s = []
        for i, m in enumerate(self.a):
            x = m(x if i == 0 else Fn.max_pool2d(x, 2))
            s.append(x)
        for i in range(3):
            x = self.b[i](torch.cat([s[2 - i], self.u[i](x)], 1))
        return torch.tanh(self.son(x))


def _klip(a):
    yol, n, toh = a
    F = np.stack(list(Y.oku(yol, (B, B))))
    if len(F) < 5:
        return np.zeros((0, 5, B, B, 3), np.uint8)
    b = np.random.RandomState(toh).randint(0, len(F) - 4, n)
    return np.stack([F[i:i + 5] for i in b])


def _tum(a):
    return a[0], np.stack(list(Y.oku(a[1], (B, B))))


def egit(ad, yollar):
    y = os.path.join(Y.CALIS, "ok_%s.pt" % ad)
    if os.path.exists(y):
        return y
    from multiprocessing import Pool
    os.makedirs(Y.CALIS, exist_ok=True)
    n = int(np.ceil(KLIP / len(yollar)))
    with Pool(6) as h:
        X = torch.from_numpy(np.concatenate(h.map(_klip, [(p, n, i) for i, p in enumerate(yollar)], chunksize=1)))
    torch.manual_seed(0)
    net = UNet().cuda().to(memory_format=torch.channels_last)
    opt = torch.optim.Adam(net.parameters(), 2e-4)
    tak = torch.optim.lr_scheduler.CosineAnnealingLR(opt, ADIM)
    t0, top = time.time(), 0.0
    for i in range(ADIM):
        x = X[torch.randint(len(X), (YIGIN,))].cuda(non_blocking=True).permute(0, 1, 4, 2, 3).float() / 127.5 - 1
        if i % 2:
            x = x.flip(-1)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            t = net(x[:, :4].flatten(1, 2).contiguous(memory_format=torch.channels_last))
        t, h = t.float(), x[:, 4]
        k = Fn.mse_loss(t, h)
        for d in (-1, -2):  # gradyan kaybi
            k = k + Fn.l1_loss(t.diff(dim=d).abs(), h.diff(dim=d).abs())
        opt.zero_grad(set_to_none=True)
        k.backward()
        opt.step()
        tak.step()
        top += float(k) if i % 50 == 0 else 0.0
        if NEFES:
            torch.cuda.synchronize()
            time.sleep(NEFES)
        if i % 1000 == 999:
            print("%s adim %d kayip %.4f sure %.0f s" % (ad, i + 1, top / 20, time.time() - t0), flush=True)
            top = 0.0
            time.sleep(10)  # soguma molasi
    torch.save(net.state_dict(), y + ".part")
    os.replace(y + ".part", y)
    return y


def ac(y):
    n = UNet().cuda().to(memory_format=torch.channels_last)
    n.load_state_dict(torch.load(y, map_location="cuda", weights_only=True))
    return n.eval()


@torch.inference_mode()
def puanla(net, F, yigin=32):
    """-> kare basina en yuksek 16 x 16 blok hatasi; ilk 4 kare 5. karenin puanini alir"""
    X = torch.from_numpy(F).cuda().permute(0, 3, 1, 2)
    p = []
    for i in range(4, len(X), yigin):
        j = torch.arange(i, min(i + yigin, len(X)), device="cuda")
        g = torch.cat([X[j - 4], X[j - 3], X[j - 2], X[j - 1]], 1).float() / 127.5 - 1
        with torch.autocast("cuda", dtype=torch.bfloat16):
            t = net(g.contiguous(memory_format=torch.channels_last))
        e = ((t.float() - (X[j].float() / 127.5 - 1)) ** 2).mean(1, keepdim=True)
        p.append(Fn.avg_pool2d(e, 16).flatten(1).amax(1).cpu().numpy())
    p = np.concatenate(p) if p else np.zeros(1)
    return np.r_[np.full(4, p[0]), p][:len(F)]


def oto_hepsi(kok, *kumeler):
    from multiprocessing import Pool
    for ds in kumeler or Y.KUME:
        if os.path.exists(os.path.join(Y.PC, "%s_normal_OK.npz" % ds)):
            continue
        N = Y.videolar(ds + "_normal")
        if ds == "shanghaitech":
            tum = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(SHT + "/**/*.avi", recursive=True)}
            E = [p for v, p in sorted(tum.items()) if v not in set(N)]
            print("shanghaitech: egitim %d video, %d kamera; esik icin %d video, %d kamera" % (len(E), len({os.path.basename(p)[:2] for p in E}), len(N), len({v[:2] for v in N})), flush=True)
            net = [ac(egit(ds, E))]
            kim = {v: [0] for v in N}
        else:
            kat = Y.katlar(ds, N)
            net = [ac(egit("%s_%d" % (ds, f), [Y.yol_bul(kok, ds, v, True) for v in N if kat[v] != f])) for f in (0, 1)]
            kim = {v: [kat[v]] for v in N}
        R = {}
        for normal, V in ((False, Y.videolar(ds)), (True, N)):
            with Pool(4) as h:
                R[normal] = {}
                for v, F in h.imap_unordered(_tum, [(v, Y.yol_bul(kok, ds, v, normal)) for v in V]):
                    R[normal][v] = np.mean([puanla(net[i], F) for i in (kim[v] if normal else range(len(net)))], 0)
        Y.z_yaz("OK", ds, Y.uydur(ds, ds, R[False]), Y.uydur(ds, ds + "_normal", R[True]), C.get_dataset_cfg(ds)["fps"])
        del net
        torch.cuda.empty_cache()
        time.sleep(20)
