# -*- coding: utf-8 -*-
"""Butun kollarin ortak degerlendirmesi (rapor VI-D). Etiketler yalnizca burada, skorlar dondurulduktan sonra okunur.

Birincil olcut, olay F1 (bilesik): iki oranin harmonik ortalamasi.
  yakalama = [basl. - 0.5 s, bitis + 2 s] araliginda en az bir uyari karesi olan olaylarin orani
  kesinlik = uyarili surenin olay icinde kalan payi (olaylarin cevresindeki 0.5 s ve 2 s'lik pay iki tarafa da sayilmaz)
2 s, kareden karara gecikmenin tasarim hedefidir (H4). Uyari sayisina dayanan eski olay F1'i hic susmayan bir kola 1.0
verdigi icin birincil olcut degildir; "sayim" anahtariyla ayrica yazilir.

Etiketsiz calisma noktasi: her kolun kendi kosulu, skor >= 0.5. Olay grubu basina ayrica raporlanir.
Grup degerlendirmesi: pozitif = gruptaki turlerin olaylari; yalnizca baska turden bir olaya dusen uyari ne dogru ne yanlistir.
"""
import numpy as np

import common as C
import evaluate as E

ONCE_S, SONRA_S = 0.5, 2.0
GRUP = {
    "shanghaitech": {"varlik": ["bicycle", "car", "motorcycle", "skateboarding"], "kinematik": ["running", "loitering"],
                     "algi_agir": ["falling", "fighting", "throwing", "jumping"], "algi_boslugu": ["hand_truck"]},
    "avenue": {"varlik": ["bicycle"], "kinematik": ["running"], "algi_agir": ["dancing", "throwing"], "yakinlik": ["too_close"]},
    "ucsd": {"varlik": ["bicycle", "car", "skateboarding"], "kinematik": []},  # tur etiketi yok; yalnizca "hepsi" anlamli
    "behave": {"varlik": [], "kinematik": ["running"], "algi_agir": ["fighting"]},
    "caviar": {"varlik": [], "kinematik": ["running"], "algi_agir": ["falling", "fighting"], "nesne": ["left_bag"]},
    "nwpu": {"varlik": ["bicycle", "car", "dog"], "kinematik": ["running", "loitering"]},  # tur etiketi yok; yalnizca "hepsi" anlamli
}


def pay(fps):
    return int(round(ONCE_S * fps)), int(round(SONRA_S * fps))


def genislet(m, once, sonra):
    r = np.asarray(m).astype(bool).copy()
    for b, e in C.runs(m):
        r[max(b - once, 0):e + 1 + sonra] = True
    return r


def sayim(yg, ya, u, fps, yok=None):
    """yg: gruptaki turlerden biri (kare), ya: herhangi bir anormallik, u: uyari (kare). yok: belirsiz kareler (yalnizca BEHAVE), yanlis uyariya sayilmaz.
    -> [olay, yakalanan, olay ici uyari karesi, yanlis uyari karesi, normal kare, kare | uyari, dogru uyari, yanlis uyari, kati isabet]"""
    o, s = pay(fps)
    yg, ya, u = np.asarray(yg) > 0, np.asarray(ya) > 0, np.asarray(u).astype(bool)
    ev, al, an = C.runs(yg), C.runs(u), C.runs(ya)
    dis = ~genislet(ya, o, s)
    if yok is not None:
        dis &= ~np.asarray(yok)
    hit = sum(bool(u[max(b - o, 0):e + 1 + s].any()) for b, e in ev)
    ort = lambda a, L: any(a[0] <= e and a[1] >= b - o for b, e in L)  # noqa: E731
    dogru = sum(ort(a, ev) for a in al)
    yanlis = sum(not ort(a, ev) and not ort(a, an) for a in al)
    kati = sum(any(a[0] <= e and a[1] >= b - o for a in al) for b, e in ev)
    return np.array([len(ev), hit, int((u & yg).sum()), int((u & dis).sum()), int(dis.sum()), u.size, dogru + yanlis, dogru, yanlis, kati], np.int64)


def oran(a, b):
    return a / float(b) if b else float("nan")


def f1(r, p):
    return 2 * r * p / (r + p) if np.isfinite(r) and np.isfinite(p) and r + p > 0 else (0.0 if np.isfinite(r) else float("nan"))


def olcut(c, fps):
    c = [float(x) for x in c]
    r, p = oran(c[1], c[0]), oran(c[2], c[2] + c[3])
    e = E.event_metrics_from_counts([c[0], c[9], c[6], c[7], c[8], c[5]], fps)
    return {"f1": f1(r, p), "yakalama": r, "kesinlik": p, "ya_dk": 60 * oran(c[3], c[4]), "ya_saat": e["fa_per_hour"], "f1_sayim": e["event_f1"]}


def olay_turu_dogrulugu(S, Y, ya, tau, fps):
    """Yakalanan her olayda, en yuksek skorlu turun gercek turlerden biri olma orani -> (dogru, isabet)"""
    d = n = 0
    o, q = pay(fps)
    m = S.max(1)
    for b, e in C.runs(ya > 0):
        a = max(b - o, 0)
        w = m[a:e + 1 + q]
        if w.size and w.max() >= tau:
            n += 1
            d += int(Y[b:e + 1, int(np.argmax(S[a + int(np.argmax(w))]))].max() > 0)
    return d, n


def gruplar(ad, dataset):
    G = {"hepsi": ad, "turlu": ad}  # turlu: yalnizca turu etiketlenmis olaylar (turu bilinmeyen olaya dusen uyari yok sayilir)
    G.update(GRUP[dataset])
    G["varlik+kinematik"] = GRUP[dataset]["varlik"] + GRUP[dataset]["kinematik"]
    return G


def grup_sayimlari(S, E_, V, k, g, tau, fps):
    return np.stack([sayim(E_[v]["cats"][:, k].max(1) if g != "hepsi" else E_[v]["anom"], E_[v]["anom"],
                           (S[v][:, k].max(1) if g != "hepsi" else S[v].max(1)) >= tau, fps, E_[v].get("belirsiz")) for v in V])


def sans(S, E_, V, k, g, tau, fps, n=40, seed=0):
    """Sans duzeyi: kolun kendi uyari dizisi (ayni oran, ayni suren uyarilar) zamanda rastgele kaydirilinca aldigi ortalama F1."""
    u = np.concatenate([(S[v][:, k].max(1) if g != "hepsi" else S[v].max(1)) >= tau for v in V])
    ke = np.cumsum([0] + [len(S[v]) for v in V])
    rng, out = np.random.RandomState(seed), []
    for _ in range(n):
        q = np.roll(u, rng.randint(int(10 * fps), max(len(u) - int(10 * fps), int(10 * fps) + 1)))
        c = sum(sayim(E_[v]["cats"][:, k].max(1) if g != "hepsi" else E_[v]["anom"], E_[v]["anom"], q[ke[i]:ke[i + 1]], fps, E_[v].get("belirsiz")) for i, v in enumerate(V))
        out.append(olcut(c, fps)["f1"])
    return float(np.mean(out))


def degerlendir(S, E_, dataset, fps, tau=0.5, videolar=None, n_boot=1000, seed=0, S_grup=None, n_sans=0):
    """S: {vid: skor[T, K]}, E_: {vid: {'anom','cats','cat_names'}}. S_grup: varlik/kinematik gruplari icin ayrica ayarlanmis skorlar
    (etiketli kollar; rakibin lehine)."""
    V = sorted(videolar or S)
    ad = E_[V[0]]["cat_names"]
    rng = np.random.RandomState(seed)
    pick = [rng.randint(0, len(V), len(V)) for _ in range(n_boot)]
    out = {"n_video": len(V), "tau": tau, "grup": {}}
    for g, turler in gruplar(ad, dataset).items():
        if not turler:
            continue
        k = [ad.index(t) for t in turler]
        Q = S_grup if S_grup is not None and g in ("varlik", "kinematik", "varlik+kinematik") else S
        cnt = grup_sayimlari(Q, E_, V, k, g, tau, fps)
        m = olcut(cnt.sum(0), fps)
        b = [olcut(cnt[p].sum(0), fps) for p in pick]
        ci = {q: [round(float(np.nanpercentile([x[q] for x in b], z)), 3) for z in (2.5, 97.5)] for q in ("f1", "yakalama", "ya_dk")} if n_boot else {}
        x = {q: round(m[q], 3) for q in ("f1", "yakalama", "kesinlik", "f1_sayim")}
        x.update(olay=int(cnt[:, 0].sum()), ya_dk=round(m["ya_dk"], 1), ya_saat=round(m["ya_saat"], 1), ci=ci, _cnt=cnt)
        if n_sans and g in ("hepsi", "varlik+kinematik"):
            x["sans"] = round(sans(Q, E_, V, k, g, tau, fps, n_sans), 3)
        out["grup"][g] = x
    ya = np.concatenate([E_[v]["anom"] for v in V])
    yc = np.concatenate([E_[v]["cats"] for v in V])
    s = np.concatenate([S[v] for v in V])
    if any(E_[v].get("belirsiz") is not None for v in V):  # kare olcutlerinde belirsiz kareler disarida
        bk = np.concatenate([~E_[v]["belirsiz"] for v in V])
        ya, yc, s = ya[bk], yc[bk], s[bk]
    nor = ya == 0
    out["auc_kare"] = round(E.auc(ya, s.max(1)), 3)
    out["auc_tur"] = {}
    for j, t in enumerate(ad):
        p = yc[:, j] > 0
        if p.any():
            out["auc_tur"][t] = round(E.auc(np.r_[np.ones(p.sum()), np.zeros(nor.sum())], np.r_[s[p, j], s[nor, j]]), 3)
    out["ece"], out["brier"] = round(E.ece(ya, s.max(1)), 3), round(E.brier(ya, s.max(1)), 3)
    td = np.sum([olay_turu_dogrulugu(S[v], E_[v]["cats"], E_[v]["anom"], tau, fps) for v in V], 0)
    out["tur_dogrulugu"] = [int(td[0]), int(td[1])]
    return out


def tur_dokumu(S, E_, fps, tau=0.5):
    """Tur basina [olay, herhangi bir uyariyla yakalanan, dogru turle yakalanan, o turden yanlis uyari suresi (s)]."""
    V, (o, q) = sorted(S), pay(fps)
    ad = E_[V[0]]["cat_names"]
    D = np.zeros((len(ad), 4))
    for v in V:
        s, Y = S[v], E_[v]["cats"]
        u, dis = s.max(1) >= tau, ~genislet(E_[v]["anom"] > 0, o, q)
        if E_[v].get("belirsiz") is not None:
            dis &= ~E_[v]["belirsiz"]
        for j in range(len(ad)):
            for b, e in C.runs(Y[:, j] > 0):
                w = slice(max(b - o, 0), e + 1 + q)
                D[j, :3] += [1, u[w].any(), (s[w, j] >= tau).any()]
            D[j, 3] += (u & dis & (s.argmax(1) == j)).sum() / float(fps)
    return {t: [int(x) for x in D[j, :3]] + [round(float(D[j, 3]), 1)] for j, t in enumerate(ad)}


def fark_araligi(a, b, grup, fps, olcutu="f1", n_boot=1000, seed=0):
    """Ayni videolarda iki kolun farki (a - b) icin eslestirilmis video bootstrap'i."""
    ca, cb = a["grup"][grup]["_cnt"], b["grup"][grup]["_cnt"]
    rng = np.random.RandomState(seed)
    f = lambda c: olcut(c.sum(0), fps)[olcutu]  # noqa: E731
    d = []
    for _ in range(n_boot):
        p = rng.randint(0, len(ca), len(ca))
        d.append(f(ca[p]) - f(cb[p]))
    return round(float(f(ca) - f(cb)), 3), [round(float(np.nanpercentile(d, z)), 3) for z in (2.5, 97.5)]


def esik_sec(S, E_, V, fps, hedef=0.8):
    """V videolarinda olay yakalama oranini hedefe ulastiran en yuksek esik -> (esik ya da None, ulasilan yakalama)"""
    (o, q), m = pay(fps), []
    for v in V:
        s = S[v].max(1)
        m += [float(s[max(b - o, 0):e + 1 + q].max()) for b, e in C.runs(E_[v]["anom"] > 0)]
    m = np.sort(m)[::-1]
    k = int(np.ceil(hedef * len(m) - 1e-9))
    if m[k - 1] <= 0:  # bazi olaylarda skor hep sifir: hedefe hicbir esikle ulasilamaz
        return None, float((m > 0).mean())
    return float(m[k - 1]), float((m >= m[k - 1]).mean())


def esit_yakalama(S, E_, V_sec, V_olc, dataset, fps, hedef=0.8, n_boot=1000):
    """Rapor VI-D, ikinci calisma noktasi: esik V_sec'te secilir, V_olc'te aynen kullanilir (etiketli; yalnizca skor kalitesi icin)."""
    t, y = esik_sec(S, E_, V_sec, fps, hedef)
    if t is None:
        return {"esik": None, "en_yuksek_yakalama": round(y, 3)}
    g = degerlendir({v: S[v] for v in V_olc}, {v: E_[v] for v in V_olc}, dataset, fps, tau=t, n_boot=n_boot)["grup"]["hepsi"]
    r = {k: g[k] for k in ("yakalama", "kesinlik", "f1", "ya_dk", "ya_saat", "ci")}
    return dict(r, esik=round(t, 4), secim_yakalama=round(y, 3))


def temiz(o):
    """JSON'a yazmadan once ic sayimlari atar."""
    if isinstance(o, dict):
        return {k: temiz(v) for k, v in o.items() if not str(k).startswith("_")}
    return o
