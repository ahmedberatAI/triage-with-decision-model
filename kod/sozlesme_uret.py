# -*- coding: utf-8 -*-
"""Rastgele saha sozlesmeleri ve egitim orneklerinin hedefleri (S1 kolu).

Her uyari turu: adlar, tanimlar ve bir dogruluk islevi. Dogruluk islevi sentetik.py'nin bir penceresini alir ve o uyarinin
gecerli olma olasiligini (0..1) ya da None (belirsiz; pencere bu sozlesmeyle kullanilmaz) dondurur.
  * olay turleri (kosu, kavga, ...): simulatorun bildigi olay araligi
  * sayisal sinirlar (hiz, bekleme, kisi sayisi, uzaklik): ozette yazan olcumle sinirin dogrudan karsilastirilmasi
  * gorulemeyen turler (sigara, cop atma, ...): ozette karsiligi yoktur; dogru yanit "uyari yok"
Test sozlesmelerinin (ShanghaiTech, Avenue ve iki yeniden yazimi) cumleleri kullanilmadi; denetim: python sozlesme_uret.py denet
"""
import os

import numpy as np

import karar as K

BIN = lambda v, e=0.25: 1.0 if v >= e else (0.0 if v <= 0.0 else None)  # noqa: E731


def _nes(o, adlar):
    """guclu ve surekli gorulduyse 1, hic gorulmediyse 0, arada None (kisa ya da dusuk guvenli algilama belirsizdir)"""
    g = [x for x in o["nesne"] if x["t"] in adlar]
    if not g:
        return 0.0
    if any(x["g"] >= 0.5 and x["s"] >= 45 for x in g):
        return 1.0
    return None


def olay(ad, esik=0.25, siniflar=(), karisan=()):
    """siniflar: olaysiz gercek videoda bu nesne yuksek guvenle goruluyorsa (ornegin park etmis arac) pencere belirsizdir; dusuk guvenli
    algilama yanlis algilamadir, yanit 0 kalir. karisan: bu olaylar surerken yanit belirsizdir."""
    def f(w, o):
        v = BIN(w["ol"].get(ad, 0.0), esik)
        if v == 1.0:
            return 1.0
        if any(w["ol"].get(k, 0.0) > 0 for k in karisan):
            return None
        if v == 0.0 and siniflar and w["bg"] == "gercek" and any(x["t"] in siniflar and x["g"] >= 0.6 for x in o["nesne"]):
            return None
        return v
    return f


def bekleme(w, o):
    if w["bg"] == "gercek" and w["dw"] < 9 and o.get("kal", 0) >= 9:  # gercek arka plandaki kisinin neden bekledigi bilinmiyor
        return None
    d = w["dw"]
    return 0.0 if d <= 9 else 1.0 if d >= 24 else (d - 9) / 15.0


def enb(*F):
    def f(w, o):
        v = [g(w, o) for g in F]
        return None if any(x is None for x in v) and max([x for x in v if x is not None] or [0]) < 1.0 else max(x for x in v if x is not None)
    return f


OLCUM = {"hiz": "fastest person", "kal": "longest stay", "kisi": "people", "yakin": "nearest two", "boy": "tallest person"}  # sayisal sinir konabilen olcumler


def sayi(alan, yon, sinir):
    def f(w, o):
        v = o.get(alan)
        return 0.0 if v is None else float(v > sinir if yon == ">" else v < sinir)
    f.alan, f.yon, f.sinir = alan, yon, sinir
    return f


def asilan(o, sinirlar):
    """Programin yaptigi karsilastirma: asilan sinirlarin metni. sinirlar: [(alan, yon, sinir)]"""
    return ["%s %g %s %g" % (OLCUM[a], o[a], y, s) for a, y, s in sinirlar if o.get(a) is not None and (o[a] > s if y == ">" else o[a] < s)]


BIS, ARA, MOT, KAY = olay("bicycle", siniflar=("bicycle",)), olay("car", siniflar=("car", "truck", "bus")), olay("motorcycle", siniflar=("motorcycle",)), olay("skateboarding")
ELA = olay("hand_truck")
KOS, DUS, KAV, DAN = olay("running", 0.25), olay("falling", 0.25), olay("fighting", 0.25), olay("dancing", 0.25)
FIR, ZIP, TOP = olay("throwing", 0.12, karisan=("ball_play",)), olay("jumping", 0.12), olay("ball_play", 0.12, karisan=("throwing",))
KOP, YAK = olay("dog", siniflar=("dog", "cat")), olay("too_close", 0.25, karisan=("too_close_belirsiz",))
YAK2 = lambda w, o: None if w["bg"] == "gercek" and o.get("boy", 0) >= 50 else YAK(w, o)  # noqa: E731
YAK3 = lambda w, o: 1.0 if o.get("boy", 0) >= 70 else None if o.get("boy", 0) >= 60 else 0.0  # noqa: E731  S2: dogrudan olculen boy; %70 ve ustu olay, 60-70 belirsiz
YAKIN = YAK3 if os.environ.get("GENIS") else YAK2
CANTA = lambda w, o: _nes(o, ("backpack", "handbag", "suitcase"))  # noqa: E731


def BIRAK(w, o):
    """Birakilan canta: guclu ve surekli gorulen, duran, yaninda kisi olmayan canta. S1'in egitim sozlesmelerinde YOK; yalnizca kucuk aglarin hedefi."""
    c = [x for x in o["nesne"] if x["t"] in ("backpack", "handbag", "suitcase")]
    if not c or all(x["k"] or (x["v"] or 0) > 0 for x in c):
        return 0.0
    return 1.0 if any(x["g"] >= 0.5 and x["s"] >= 45 and x["v"] == 0 and not x["k"] for x in c) else None


MOT0 = lambda w, o: None if w["ol"].get("e_scooter", 0) > 0 else MOT(w, o)  # noqa: E731

# anahtar: (agirlik, grup, dogruluk, [adlar], [tanimlar]). Ayni gruptan en cok bir tur secilir (anlamlari ortusur).
TUR = {
    "bicycle": (3.0, ("bis",), BIS, ["bicycle", "bike", "cycling", "bicycles", "pedal cycle"],
                ["a bicycle can be seen here, no matter if it is ridden or walked", "somebody has brought a bicycle into this area", "a cyclist or a pushed bike is in view",
                 "bikes must stay outside; report any bike", "a bicycle of any kind enters the area, with or without a rider"]),
    "bicycle_ridden": (0.6, ("bis",), lambda w, o: None if w["bg"] == "gercek" and BIS(w, o) is None else BIN(w["ol"].get("bicycle_ridden", 0.0)), ["riding a bicycle", "cyclist", "bike riding"],
                       ["somebody rides a bicycle; walking next to a bicycle is fine", "a cyclist is riding; pushing the bike by hand is accepted here"]),
    "car": (2.6, ("ara",), ARA, ["car", "motor vehicle", "automobile", "car or lorry", "four-wheeled vehicle"],
            ["a passenger car, van, lorry or bus drives or stands here", "any four-wheeled motor vehicle is in the area", "a car or a larger vehicle has entered", "automobiles, delivery vans, lorries and buses are forbidden here"]),
    "motorcycle": (2.2, ("mot",), MOT, ["motorcycle", "motorbike", "motorised two-wheeler", "moped or scooter", "powered two-wheeler"],
                   ["a motorbike, moped or powered scooter is in the area", "somebody rides a motorised two-wheeler such as a motorbike or an e-scooter", "motorbikes, mopeds and electric scooters are not permitted"]),
    "motorbike": (0.4, ("mot",), MOT0, ["motorbike", "motorcycle"], ["a motorbike or moped drives or stands here", "motorbikes must not enter this area"]),
    "vehicle": (0.8, ("ara", "mot"), enb(ARA, MOT), ["vehicle", "motor traffic", "motorised vehicle"],
                ["any motorised vehicle is here: car, van, lorry, bus, motorbike or moped", "motor traffic of any kind enters; bicycles are not meant"]),
    "wheels": (0.6, ("bis", "ara", "mot", "kay", "ela"), enb(BIS, ARA, MOT, KAY, ELA), ["wheels", "anything on wheels", "wheeled traffic"],
               ["anything on wheels is in the area: bicycle, scooter, skateboard, cart, motorbike or car", "wheeled traffic of any kind, powered or not, is forbidden"]),
    "skateboarding": (2.6, ("kay",), KAY, ["skateboarding", "skateboard", "skater", "board riding"],
                      ["someone moves along standing on a skateboard", "a skateboarder rolls through the area", "skateboards must not be used here", "a person glides on a board with small wheels"]),
    "hand_truck": (2.2, ("ela",), ELA, ["hand truck", "trolley", "cart", "pushcart", "hand cart", "goods trolley"],
                   ["somebody wheels goods along on a trolley or sack truck", "a cart, trolley or sack truck is being moved by hand", "goods are transported with a hand cart"]),
    "running": (3.4, ("kos", "hiz"), KOS, ["running", "runner", "jogging or running", "person running", "sprinting"],
                ["somebody is running or jogging; a fast walk does not count", "a person runs instead of walking", "running is not permitted, even a slow jog; quick walking is acceptable",
                 "somebody rushes through at running pace", "people are running, for example fleeing or chasing"]),
    "loitering": (2.0, ("bek",), bekleme, ["loitering", "lingering", "prolonged stay", "waiting around", "hanging around"],
                  ["somebody remains at one place for a long period without moving on; short pauses are normal", "a person hangs about in the same area and does not leave; a stop of a few seconds is fine",
                   "a person waits around at one place far longer than usual", "nobody should remain standing here for long; stopping briefly is acceptable"]),
    "falling": (2.8, ("dus",), DUS, ["falling", "fall", "person down", "collapse", "person on the ground"],
                ["somebody falls or has collapsed and lies on the floor", "a person drops to the ground or stays lying there", "someone is down on the ground and may need help", "a person trips, tumbles or collapses"]),
    "fighting": (2.6, ("kav",), KAV, ["fighting", "fight", "scuffle", "brawl", "physical violence"],
                 ["two or more people struggle, hit or wrestle with each other; walking or talking close together is normal", "a physical fight or a scuffle breaks out",
                  "people attack each other physically; standing near each other is no reason for an alert", "persons shove, hit or wrestle each other"]),
    "throwing": (2.4, ("fir",), FIR, ["throwing", "thrown object", "object thrown", "throwing things"],
                 ["somebody throws something through the air; holding or carrying it is fine", "an object is thrown by a person", "items such as bags, bottles or paper are thrown", "something is hurled by a person"]),
    "jumping": (2.0, ("zip",), ZIP, ["jumping", "leaping", "jumps", "hopping"], ["somebody jumps up or leaps", "a person hops or jumps instead of walking", "jumping up and down or leaping over something"]),
    "dancing": (1.4, ("dan",), DAN, ["dancing", "dance", "exercising on the spot", "large body movements"],
                ["somebody dances on the spot", "a person keeps moving arms and body strongly without walking on", "someone performs dance or gymnastics moves here"]),
    "too_close": (1.6, ("yak",), YAKIN, ["too close", "person at the camera", "camera approach", "close to the lens"],
                  ["somebody stands or walks right in front of the camera and covers a large part of the view", "a person comes so near to the camera that the body takes up most of the picture height",
                   "the view is largely filled by one person who is right at the camera"]),
    "dog": (0.8, ("kop",), KOP, ["dog", "animal", "pet"], ["a dog is in the area, on a leash or not", "an animal such as a dog is in view", "pets are not allowed here"]),
    "ball_play": (0.9, ("top", "fir"), TOP, ["ball game", "playing with a ball", "ball sports"], ["people play with a ball here", "a ball is thrown or kicked around for play", "ball games are not permitted"]),
    "bag": (1.1, ("can",), CANTA, ["bag", "luggage", "bags", "carried bag"], ["somebody has a rucksack, handbag or suitcase with them; no bags may be brought in", "any luggage or bag is visible; this area must stay free of bags",
                                                                          "a visitor brings a rucksack, purse or suitcase"]),
}
# bir tek nesne sinifini soran uyarilar (algilayicinin ham sinif adi)
for _s, _a, _g in (("suitcase", 0.4, ("can",)), ("umbrella", 0.25, ()), ("bench", 0.25, ()), ("bird", 0.2, ()), ("sports_ball", 0.3, ("top", "fir")), ("truck", 0.3, ("ara",)), ("frisbee", 0.2, ()), ("chair", 0.2, ())):
    _d = _s.replace("_", " ")
    TUR["nesne_" + _s] = (_a, _g, (lambda s: lambda w, o: _nes(o, (s,)))(_s), [_d, _d + " in view"], ["a %s is in the picture" % _d, "somebody has brought or left a %s here" % _d, "no %s may be present in this area" % _d])
# gorulemeyen turler: ozette karsiligi olmayan uyarilar
GIZLI = {
    "smoking": ["a person smokes", "somebody lights a cigarette in the no-smoking zone"],
    "littering": ["rubbish is dropped on the floor", "somebody leaves litter behind"],
    "photography": ["somebody takes photographs or films", "a person points a camera or phone at the building"],
    "fire": ["flames or smoke are visible", "something is burning"],
    "graffiti": ["somebody sprays or writes on a wall"],
    "wrong direction": ["a person walks against the marked one-way direction"],
    "door left open": ["the entrance door stays open"],
    "eating": ["somebody eats or drinks in this area"],
    "no helmet": ["a worker is not wearing a helmet"],
    "climbing": ["somebody climbs over the fence or up a wall"],
    "phone use": ["a person looks at a phone while walking"],
}
# sayisal sinirlar: (agirlik, grup, alan, yon, sinir uretici, adlar, tanim kaliplari)
SAYI = [
    (1.2, ("kos", "hiz"), "hiz", ">", lambda r: round(float(r.choice([r.uniform(0.8, 2.0), r.uniform(2.0, 6.0)])), 1), ["speeding", "fast movement", "moving too fast", "speed limit"],
     ["somebody moves faster than %s m/s", "a person exceeds %s m/s, the highest speed permitted here", "movement above %s m/s; this is a slow zone"]),
    (0.9, ("bek",), "kal", ">", lambda r: int(r.choice([5, 6, 8, 10, 12, 15, 20, 25, 30, 40])), ["overstaying", "waiting limit", "stay limit"],
     ["somebody stays at the same place for more than %s seconds", "a person remains around one spot longer than %s seconds"]),
    (0.9, ("say",), "kisi", ">", lambda r: int(r.integers(1, 12)), ["crowding", "too many people", "gathering", "occupancy limit"],
     ["more than %s people are in view at the same time", "over %s persons are present; the area must not be crowded"]),
    (0.5, ("cift",), "yakin", "<", lambda r: round(float(r.uniform(0.3, 2.0)), 1), ["distance rule", "people too near each other"],
     ["two people are less than %s metres apart", "the distance between two persons falls below %s m"]),
    (0.5, ("yak",), "boy", ">", lambda r: int(r.choice([30, 40, 50, 60, 70, 80])), ["camera approach", "too near the camera"],
     ["a person takes up more than %s percent of the picture height"]),
    (0.4, ("say",), "kisi", ">", lambda r: 0, ["intrusion", "person in closed area", "presence"], ["any person is in the area; nobody may be here (limit %s)", "the area is closed; report every person who enters (limit %s)"]),
]
IZIN = {"bis": ["bicycles, ridden or pushed", "cycling"], "ara": ["delivery vans and cars", "cars"], "mot": ["mopeds and motorbikes"], "kay": ["skateboards"], "ela": ["trolleys and carts"], "kos": ["running and jogging"],
        "bek": ["waiting and standing around for any length of time"], "kop": ["dogs on a leash"], "top": ["ball games"], "dan": ["dancing"], "can": ["bags and rucksacks"]}
IZIN_OLAY = {"bis": "bicycle", "ara": "car", "mot": "motorcycle", "kay": "skateboarding", "ela": "hand_truck", "kos": "running", "kop": "dog", "top": "ball_play", "dan": "dancing"}

YER = ["a pedestrian street", "the forecourt of a railway station", "a park path", "the corridor of a shopping mall", "a factory yard", "the entrance of a primary school", "a hospital corridor", "a town square",
       "a bus stop", "a museum hall", "the aisle of a warehouse", "the courtyard of a housing estate", "a footbridge", "the lobby of an office building", "a library entrance", "a sports centre foyer", "a metro platform",
       "a promenade by the river", "the walkway between two faculty buildings", "a loading area", "an airport arrivals hall", "the path along a dormitory", "a market lane", "a playground", "a covered passage"]
NORMAL = ["Pedestrians pass through all day, alone or together, and may pause for a moment.", "Normal activity is people on foot walking by, talking or standing briefly.", "People on foot are the only expected users.",
          "Usually a few people cross the picture; small groups are common.", "Walking, meeting and short waiting are ordinary here.", "Visitors walk through in both directions; groups are ordinary.", ""]
KALIP = ["A fixed camera shows %s. %s", "The camera is mounted above %s. %s", "Static camera, %s. %s", "This camera monitors %s. %s", "One stationary camera covers %s. %s"]


def sozlesme(r):
    """-> (sozlesme sozlugu, [(ad, dogruluk islevi)], izinli olaylar)"""
    n = int(r.choice(np.arange(1, 13), p=np.array([2, 4, 7, 9, 11, 13, 13, 12, 11, 9, 6, 3]) / 100.0))
    grup, L = set(), []
    izinli = []
    if r.random() < 0.28:
        g = list(IZIN)
        for x in r.choice(len(g), int(r.integers(1, 3)), replace=False):
            izinli.append(g[x])
            if not (r.random() < 0.25 and g[x] in ("bis", "mot", "kay", "ela")):  # bazen genel bir uyari ("anything on wheels") izinle daraltilir
                grup.add(g[x])
    H = [("t", k, v[0], v[1]) for k, v in TUR.items()] + [("s", i, v[0], v[1]) for i, v in enumerate(SAYI)] + [("g", k, 0.22, ("g_" + k,)) for k in GIZLI]
    w = np.array([h[2] for h in H], float)
    for j in r.choice(len(H), len(H), replace=False, p=w / w.sum()):
        if len(L) >= n:
            break
        t, k, _, g = H[j]
        if any(x in grup for x in g):
            continue
        if t == "t":
            _, _, f, ad, tn = TUR[k]
            ad, tn = ad[r.integers(len(ad))], tn[r.integers(len(tn))]
            anah = k
        elif t == "s":
            _, _, alan, yon, ur, ad, tn = SAYI[k]
            sn = ur(r)
            ad, tn, f = ad[r.integers(len(ad))], tn[r.integers(len(tn))] % sn, sayi(alan, yon, sn)
            if sn == 0 and alan == "kisi":
                tn = tn.replace(" (limit 0)", "")
            anah = "sayi_" + alan
        else:
            ad, tn, anah = k, GIZLI[k][r.integers(len(GIZLI[k]))], "gizli"
            f = (lambda kk: lambda w, o: None if kk == "climbing" and (w["ol"].get("jumping") or w["ol"].get("falling")) else 0.0)(k)
        if ad in [a for a, _, _, _ in L]:
            continue
        grup |= set(g)
        L.append((ad, tn, f, anah))
    order = r.permutation(len(L))
    L = [L[i] for i in order]
    s = {"scene": (KALIP[r.integers(len(KALIP))] % (YER[r.integers(len(YER))], NORMAL[r.integers(len(NORMAL))])).strip(), "alerts": {a.replace(" ", "_") if r.random() < 0.5 else a: t for a, t, _, _ in L}}
    if izinli:
        s["allowed"] = " and ".join(IZIN[g][r.integers(len(IZIN[g]))] for g in izinli)
    return s, [(a, f, k) for a, _, f, k in L], [IZIN_OLAY[g] for g in izinli if g in IZIN_OLAY]


def hedef(w, F, izinli):
    """-> [yok, tur1..turK] olasiliklari ya da None (pencere bu sozlesme icin belirsiz)."""
    o = w["o"]
    q = []
    for _, f, k in F:
        v = f(w, o)
        if v is None:
            return None
        if k == "wheels" and v == 1.0 and izinli:
            kalan = [e for e in ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck") if e not in izinli and w["ol"].get(e, 0.0) > 0]
            v = 1.0 if any(w["ol"][e] >= 0.25 for e in kalan) else (None if kalan else 0.0)
            if v is None:
                return None
        q.append(v)
    q = np.array(q)
    yok = float(np.prod(1 - q))
    return np.r_[yok, (1 - yok) * q / max(q.sum(), 1e-9)]


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["denet"]:
        kendi = {t.strip().lower() for v in TUR.values() for t in v[4]} | {t.lower() for v in GIZLI.values() for t in v}
        for ad in sorted(os.listdir(os.path.join(K.KOD, "sozlesme"))):
            if ad.endswith(".json"):
                s = K.sozlesme_yukle(ad[:-5])
                ortak = [t for t in s["alerts"].values() if t.strip().lower() in kendi]
                print(ad, "ortak cumle:", ortak)
    else:
        r = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
        for _ in range(3):
            s, F, iz = sozlesme(r)
            print(K.onek_metni2(s).split("<state>")[1].split("How to read")[0], iz, [k for _, _, k in F], "\n")
