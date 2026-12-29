# -*- coding: utf-8 -*-
"""Temiz test kumelerinin (UCSD, BEHAVE, CAVIAR) dogruluk okuyucusu. Etiketler INDIRILMEDEN / ACILMADAN once yazildi (24 Aralik);
bicimler kumelerin resmi sayfalarindaki ve belgelerindeki tanimlardan alindi, denetim ornek (uydurma) dosyalarla yapildi: python labels_yeni.py --dene

Donen sozluk: {"anom": int8[T], "cats": int8[T, K], "cat_names": [...], "belirsiz": bool[T]}
  belirsiz: hicbir etiketin kapsamadigi kareler (yalnizca BEHAVE); ne yakalamaya ne yanlis uyariya sayilir.

Esleme (ON_KAYIT.md, 24 Aralik):
  UCSD    <- UCSDped1.m / UCSDped2.m icindeki gt_frame araliklari. Tur bilgisi yok: yalnizca "anom" dolar.
  BEHAVE  <- markup.txt. Chase, RunTogether = running; Fight = fighting; diger etiketler normal; etiketsiz kareler belirsiz.
  NWPU    <- NWPU_Campus_gt.npz: video adi -> kare basina 0 (normal) / 1 (olagandisi); bicim arsivdeki read_gt_file.py'den. Tur bilgisi yok.
  CAVIAR  <- klibin XML dosyalari (birden coksa birlesimi). Rolu fighter(s) = fighting; hareketi running = running; rolu left object = left_bag;
             rolu left victim, ya da baglami drop (dead/down) olup durumu inactive, ya da resmi aciklamasi "yere yigilma / yerde kivranma / yere dusme"
             olan uc klipte (Rest_SlumpOnFloor, Rest_WiggleOnFloor, Rest_FallOnFloor) durumu inactive olan kisi = falling.
"""
import argparse
import glob
import os
import re
import xml.etree.ElementTree as ET

import numpy as np

import common as C

VERI = os.path.join(os.path.expanduser("~"), "proje", "veri")
YERDE = ("Rest_SlumpOnFloor", "Rest_WiggleOnFloor", "Rest_FallOnFloor")
YENI = ("ucsd", "behave", "caviar", "nwpu")


def _bos(ds, T):
    ad = C.get_dataset_cfg(ds)["cats"]
    return {"anom": np.zeros(T, np.int8), "cats": np.zeros((T, len(ad)), np.int8), "cat_names": list(ad), "belirsiz": np.zeros(T, bool)}


# ------------------------------------------------------------------ UCSD
def ucsd_oku(metin):
    """-> [[(bas, son), ...] klip sirasiyla], 1'den baslayan kare numaralari, iki uc da dahil"""
    out = []
    for s in metin.splitlines():
        s = s.split("%")[0]
        m = re.search(r"gt_frame\s*=\s*\[?([^\];]*)\]?", s)
        if m:
            out.append([(int(a), int(b)) for a, b in re.findall(r"(\d+)\s*:\s*(\d+)", m.group(1))])
    return out


def ucsd(vid, T, kok=None):
    p, n = re.match(r"(ped[12])_Test(\d+)$", vid).groups()
    y = glob.glob(os.path.join(kok or os.path.join(VERI, "ucsd", "dogruluk"), "**", "UCSD%s.m" % p), recursive=True)
    with open(y[0], encoding="latin-1") as f:
        L = ucsd_oku(f.read())
    r = _bos("ucsd", T)
    for a, b in L[int(n) - 1]:
        r["anom"][a - 1:b] = 1
    return r


# ------------------------------------------------------------------ BEHAVE
BEH = {"chase": "running", "runtogether": "running", "fight": "fighting"}


def behave_oku(metin):
    """-> [(bas, son, etiket)] ; satir: [kimlikler] ; [kimlikler] ; bas ; son ; etiket"""
    out = []
    for s in metin.splitlines():
        p = [x.strip() for x in s.split("//")[0].split(";")]  # "InGroup //(2 joins)": etiketten sonra aciklama olabiliyor
        z = [int(x) for x in p if re.fullmatch(r"\d+", x)]
        e = [x for x in p if re.fullmatch(r"[A-Za-z][A-Za-z ]+", x) and x.lower() not in ("start", "end", "label")]
        if len(z) >= 2 and e:
            out.append((z[-2], z[-1], e[-1].replace(" ", "").lower()))
    return out


def behave(vid, T, kok=None):
    n0 = int(re.match(r"(\d+)-(\d+)$", vid).group(1))
    with open(os.path.join(kok or os.path.join(VERI, "behave", "dogruluk"), "markup.txt"), encoding="latin-1") as f:
        L = behave_oku(f.read())
    r = _bos("behave", T)
    kap = np.zeros(T, bool)
    for a, b, e in L:
        i, j = max(a - n0, 0), min(b - n0 + 1, T)
        if j <= i:
            continue
        kap[i:j] = True
        if e in BEH:
            r["cats"][i:j, r["cat_names"].index(BEH[e])] = 1
    r["anom"] = r["cats"].max(1)
    r["belirsiz"] = ~kap
    return r


# ------------------------------------------------------------------ CAVIAR
def _al(h, ad):
    e = h.find(ad)
    return re.sub(r"[\s_-]+", " ", (e.text or "").strip().lower()) if e is not None else ""


def caviar_oku(yol, vid, r, sozluk=None):
    ad = r["cat_names"]
    T = len(r["anom"])
    for fr in ET.parse(yol).getroot().iter("frame"):
        t = int(fr.get("number"))
        if not 0 <= t < T:
            continue
        r["belirsiz"][t] = False
        for kutu in ("object", "group"):
            for o in fr.iter(kutu):
                for h in o.iter("hypothesis"):
                    har, rol, bag, dur = (_al(h, k) for k in ("movement", "role", "context", "situation"))
                    if sozluk is not None:
                        k = (kutu, har, rol, bag, dur)
                        sozluk[k] = sozluk.get(k, 0) + 1
                    if rol in ("fighter", "fighters"):
                        r["cats"][t, ad.index("fighting")] = 1
                    if har == "running":
                        r["cats"][t, ad.index("running")] = 1
                    if rol in ("left object", "leftobject", "leaving object"):  # belgede "left object", dosyalarda "leaving object": rol esyanin kendisinde
                        r["cats"][t, ad.index("left_bag")] = 1
                    elif "victim" in rol or (dur == "inactive" and (bag.startswith("drop") or vid in YERDE)):
                        r["cats"][t, ad.index("falling")] = 1
    return r


def caviar(vid, T, kok=None, sozluk=None):
    r = _bos("caviar", T)
    L = sorted(glob.glob(os.path.join(kok or os.path.join(VERI, "caviar", "dogruluk"), vid, "*.xml")))
    if not L:
        raise IOError("etiket yok: %s" % vid)
    r["belirsiz"][:] = True  # etiketin kapsamadigi kareler (videolarin sonunda 1, bir klipte 107 kare) sayilmaz
    for y in L:
        caviar_oku(y, vid, r, sozluk)
    r["anom"] = r["cats"].max(1)
    return r


# ------------------------------------------------------------------ NWPU Campus
def nwpu(vid, T, kok=None):
    with np.load(os.path.join(kok or os.path.join(VERI, "nwpu", "dogruluk"), "NWPU_Campus_gt.npz")) as z:
        k = [a for a in z.files if os.path.splitext(os.path.basename(a))[0] == vid]
        assert len(k) == 1, (vid, k)
        g = np.asarray(z[k[0]]).ravel()
    r, n = _bos("nwpu", T), min(T, len(g))
    if abs(T - len(g)) > 25:
        raise ValueError("%s: kare sayisi %d, etiket %d" % (vid, T, len(g)))
    r["anom"][:n] = g[:n] > 0
    r["belirsiz"][n:] = True  # etiketin bittigi yerden sonraki kareler (en cok 1 s)
    return r


def yukle(ds, vid, T, kok=None):
    return {"ucsd": ucsd, "behave": behave, "caviar": caviar, "nwpu": nwpu}[ds](vid, T, kok)


# ------------------------------------------------------------------ ornek dosyalarla denetim
def dene():
    import tempfile
    k = tempfile.mkdtemp()
    with open(os.path.join(k, "UCSDped1.m"), "w") as f:
        f.write("TestVideoFile = {};\nTestVideoFile{end+1}.gt_frame = [3:5];\nTestVideoFile{end+1}.gt_frame = [1:2, 7:9];\n")
    r = ucsd("ped1_Test002", 10, k)
    assert r["anom"].tolist() == [1, 1, 0, 0, 0, 0, 1, 1, 1, 0] and r["cats"].sum() == 0 and not r["belirsiz"].any()
    assert ucsd("ped1_Test001", 10, k)["anom"].tolist() == [0, 0, 1, 1, 1, 0, 0, 0, 0, 0]
    with open(os.path.join(k, "markup.txt"), "w") as f:
        f.write("ID1;ID2;Start;End;Label\n[3,4] ;;101;104;WalkTogether\n[2];[0,1];103;106;Chase\n[2];[0,1];108;109;Fight\n[1];;90;101;InGroup\n")
    r = behave("100-119", 20, k)
    a = r["cat_names"]
    assert r["cats"][:, a.index("running")].nonzero()[0].tolist() == [3, 4, 5, 6] and r["cats"][:, a.index("fighting")].nonzero()[0].tolist() == [8, 9]
    assert (~r["belirsiz"]).nonzero()[0].tolist() == [0, 1, 2, 3, 4, 5, 6, 8, 9] and r["anom"].sum() == 6
    H = '<%s id="0"><hypothesislist><hypothesis evaluation="1.0" id="1" prev="1.0"><movement evaluation="1.0">%s</movement><role evaluation="1.0">%s</role><context evaluation="1.0">%s</context><situation evaluation="1.0">%s</situation></hypothesis></hypothesislist></%s>'
    h = lambda b, *q: H % ((b,) + q + (b,))  # noqa: E731
    K = [("object", "walking", "walker", "walking", "moving"), ("object", "active", "fighter", "fighting", "interacting"), ("group", "movement", "fighters", "fighting", "split up"),
         ("object", "running", "walker", "fighting", "moving"), ("object", "inactive", "left object", "leaving object", "inactive"), ("object", "inactive", "left victim", "fighting", "inactive"),
         ("object", "inactive", "walker", "drop down", "inactive"), ("object", "walking", "walker", "drop down", "moving"), ("object", "inactive", "browser", "browsing", "inactive")]
    for v in ("Test_Klip", "Rest_FallOnFloor"):
        os.makedirs(os.path.join(k, v))
        with open(os.path.join(k, v, "x.xml"), "w") as f:
            f.write('<?xml version="1.0"?><dataset name="x">' + "".join('<frame number="%d"><objectlist>%s</objectlist><grouplist>%s</grouplist></frame>' % (
                i, h(*q) if q[0] == "object" else "", h(*q) if q[0] == "group" else "") for i, q in enumerate(K)) + "</dataset>")
    r = caviar("Test_Klip", 9, k)
    a = r["cat_names"]
    g = lambda t: r["cats"][:, a.index(t)].nonzero()[0].tolist()  # noqa: E731
    assert (g("fighting"), g("running"), g("left_bag"), g("falling")) == ([1, 2], [3], [4], [5, 6]), (g("fighting"), g("running"), g("left_bag"), g("falling"))
    r = caviar("Rest_FallOnFloor", 9, k)
    assert g("falling") == [5, 6, 8]
    np.savez(os.path.join(k, "NWPU_Campus_gt.npz"), **{"D001_01": np.r_[np.zeros(5), np.ones(3), np.zeros(2)].astype(np.uint8), "D001_02": np.zeros(9)})
    r = nwpu("D001_01", 11, k)
    assert r["anom"].nonzero()[0].tolist() == [5, 6, 7] and r["belirsiz"].nonzero()[0].tolist() == [10] and nwpu("D001_02", 8, k)["anom"].sum() == 0
    print("okuyucular ornek dosyalarda dogru")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dene", action="store_true")
    if ap.parse_args().dene:
        dene()
