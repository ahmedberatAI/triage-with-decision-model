# -*- coding: utf-8 -*-
"""S1 egitim ornekleri: sentetik pencere havuzu (sentetik.py) + rastgele sozlesmeler (sozlesme_uret.py) -> egitim adimlari.

Bir adim = bir sozlesme (sabit onek) + ayni sahadan 16 pencere. Hedef, simulatorun bildigi dogrudur; insan etiketi yoktur.
Bilesim: pencerelerin 1/3'unde sozlesmedeki bir uyari gecerli, 1/6'sinda sozlesmede olmayan bir olay suruyor (dogru yanit "uyari
yok"), 1/2'si olaysiz. Olaysizlarin yarisi, sahanin en cok yaniltan pencerelerinden (yuksek hiz, alcak durus, ...) secilir.
  python s1_veri.py kur --havuz havuz.jsonl --out adimlar.jsonl --saha-basina 2 --tohum 1
"""
import argparse
import collections
import json
import multiprocessing as mp
import os

import numpy as np

import karar as K
import ozet2 as Z
import sozlesme_uret as SU

DAL = 16
DOGAL = bool(os.environ.get("DOGAL"))  # S2: dogal agirlikli olaysiz ornekler
YAN = {"bag", "bag_goruldu", "bicycle_ridden", "bicycle_pushed", "belirsiz_arac", "firlatma_izi", "too_close_belirsiz", "e_scooter"}  # olay sayilmayan isaretler
OLGU = ("- limits_passed: " if Z.SURUM == 0 else "- limits passed: ") + "numeric limits of the site contract that a measurement has passed. The program makes this comparison and it is exact."
#        olcum   metin                          birim   yuksek taraf mi
TIPIK = [("hiz", "fastest person", " m/s", 1), ("pos", "lowest posture", "", 0), ("bas", "head drop", "%", 1), ("zip", "bounce", " m", 1), ("can", "liveliest on the spot, shape change", "", 1),
         ("ck_v", "restless pair, back and forth", " m/s", 1), ("kal", "longest stay", " s", 1), ("boy", "tallest person", "%", 1)]


def tipik_metni(O):
    """Etiketsiz olcumlerden sahanin tipik degerleri (ortanca; 20 gozlemde 1 asilan ya da altina inilen deger)"""
    O = [o for o in O if o["kisi"] > 0]
    L = ["Typical values at this site, from unlabeled recordings (middle value; passed in 1 of 20 observations):"]
    for a, ad, b, y in TIPIK:
        v = [o[a] for o in O if o.get(a) is not None]
        if len(v) >= 20:
            L.append("- %s: %.2g%s; %s %.2g%s" % (ad, np.median(v), b, "above" if y else "below", np.percentile(v, 95 if y else 5), b))
    return "\n".join(L + ["Values near the middle are normal movement and measurement noise, not evidence of an alert."]) if len(L) > 3 else None


def zorluk(o):
    """Olaysiz pencerenin ne kadar yaniltici oldugu: olcumlerin olagan degerlere oraninin en buyugu"""
    v = [o.get("hiz", 0) / 2.2, o.get("khiz", 0) / 4.0, max(1.9 - o.get("pos", 3), 0) / 0.6, o.get("bas", 0) / 25.0, o.get("zip", 0) / 0.2, o.get("can", 0) / 1.6, o.get("ck_v", 0) / 0.9, o.get("kal", 0) / 20.0, o.get("boy", 0) / 65.0]
    v += [n["g"] / 0.5 for n in o["nesne"] if n["t"] in ("bicycle", "car", "motorcycle", "skateboard", "truck", "bus", "suitcase", "dog", "sports_ball")]
    return max(v) + (0.5 if "ucan" in o else 0)


def adim(W, r, tipik):
    """W: bir sahanin pencereleri. -> egitim adimi ya da None"""
    for _ in range(12):
        s, F, izinli = SU.sozlesme(r)
        H = [SU.hedef(w, F, izinli) for w in W]
        poz, dis, nor = collections.defaultdict(list), [], []
        for i, (w, h) in enumerate(zip(W, H)):
            if h is None:
                continue
            if h[0] < 0.5:
                poz[int(np.argmax(h[1:]))].append(i)
            elif set(w["ol"]) - YAN:
                dis.append(i)
            else:
                nor.append(i)
        if poz and len(nor) >= 6 and sum(map(len, poz.values())) >= 3:
            break
    else:
        return None
    sec, t = [], list(poz)
    np_ = int(r.binomial(DAL, 1 / 3.0))
    for _ in range(np_):  # uyari turleri arasinda dengeli
        L = poz[t[r.integers(len(t))]]
        sec.append(L[r.integers(len(L))])
    nd = min(int(r.binomial(DAL - np_, 0.25)), len(dis))
    sec += [int(x) for x in r.choice(dis, nd, replace=False)] if nd else []
    k = DAL - len(sec)
    zor = sorted(nor, key=lambda i: -W[i]["_z"])[:max(len(nor) // 5, 4)]
    kz = min(k // (4 if DOGAL else 2), len(zor))
    sec += [int(x) for x in r.choice(zor, kz, replace=False)]
    sec += [int(x) for x in r.choice(nor, k - kz, replace=k - kz > len(nor))]
    # DOGAL: zor orneklerin fazla secilmesi olasiliklari asagi cekmesin; her olaysiz ornek, havuzdaki dogal payina gore agirlik alir
    zk = set(zor)
    ag = {i: (k / len(nor)) / ((kz / len(zor) if i in zk else 0) + (k - kz) / len(nor)) for i in nor} if DOGAL and k else {}
    sinir = [(f.alan, f.yon, f.sinir) for _, f, _ in F if hasattr(f, "alan")]
    olgu, tip = bool(sinir) and r.random() < 0.5, tipik is not None and r.random() < 0.4
    tip = tip and Z.SURUM > 0  # S3: tipik deger satirlari kullanilmaz
    ek = "\n".join(([OLGU] if olgu else []) + ([tipik] if tip else []))
    D = []
    for i in sec:
        w, h = W[i], H[i]
        e = F[int(np.argmax(h[1:]))][2] if h[0] < 0.5 else ("dis" if set(w["ol"]) - YAN else "normal")
        D.append(dict({"o": Z.metin(w["o"], SU.asilan(w["o"], sinir) if olgu else None), "h": [round(float(v), 4) for v in h], "e": e}, **({"w": round(ag[i], 3)} if i in ag else {})))
    r.shuffle(D)
    return {"onek": K.onek_metni2(s, W[0]["P"], ek), "sa": W[0]["sa"], "bg": W[0]["bg"], "tipik": tip, "olgu": olgu, "tur": [k for _, _, k in F], "dal": D}


def _saha(a):
    sa, satir, n, tohum = a
    W = [json.loads(l) for l in satir]
    for w in W:
        if Z.SURUM == 0:
            w["o"] = Z.json_ile(w["o"], w.pop("ozet"))
        w["_z"] = zorluk(w["o"])
    bos = [w["o"] for w in W if w["ev"] == 0]
    r = np.random.default_rng([tohum] + [int(x) for x in sa.split("_")])
    return [x for x in (adim(W, r, tipik_metni(bos) if len(bos) >= 40 else None) for _ in range(n)) if x]


def kur(a):
    S = collections.defaultdict(list)
    for h in a.havuz:
        with open(os.path.expanduser(h), encoding="utf-8") as f:
            for l in f:
                S[l[8:l.index('"', 8)]].append(l)
    A = []
    with mp.Pool(a.jobs) as q:
        for L in q.imap_unordered(_saha, [(k, v, a.saha_basina, a.tohum) for k, v in S.items()], chunksize=4):
            A += L
    A.sort(key=lambda x: (x["sa"], x["onek"]))
    np.random.default_rng(a.tohum).shuffle(A)
    with open(os.path.expanduser(a.out), "w", encoding="utf-8") as f:
        for x in A:
            f.write(json.dumps(x) + "\n")
    C = collections.Counter(d["e"] for x in A for d in x["dal"])
    print("saha", len(S), "adim", len(A), "ornek", sum(C.values()), "tipik degerli", sum(x["tipik"] for x in A), "olgulu", sum(x["olgu"] for x in A), "gercek arka plan", sum(x["bg"] == "gercek" for x in A))
    print(C.most_common())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    u = sp.add_parser("kur")
    u.add_argument("--havuz", nargs="+", required=True)
    u.add_argument("--out", required=True)
    u.add_argument("--saha-basina", type=int, default=2)
    u.add_argument("--tohum", type=int, default=1)
    u.add_argument("--jobs", type=int, default=18)
    kur(ap.parse_args())
