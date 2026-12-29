# -*- coding: utf-8 -*-
"""Canli kosuda ciktisi eksik olan videolari yazar. Tam sayilma kosulu: .karar.json okunabiliyor, hatasiz ve kare sayisi cevrimdisi
dokumle ayni (kart kapanirsa son dosyalar yarim kalabilir). python3 canli_kalan.py CIKTI_KLASORU KUME video..."""
import json
import os
import sys

import common as C


def tam(o, ds, vid):
    try:
        k = json.load(open(os.path.join(o, vid + ".karar.json")))
        with open(os.path.join(o, vid + ".jsonl")) as f:
            L = [json.loads(l) for l in f]
        y = os.path.join(C.SONUC, "dumps", ds, vid + ".jsonl")
        if os.path.exists(y):
            with open(y) as f:
                n = sum(1 for _ in f)
        else:  # cevrimdisi dokumu olmayan (yeni) kume: hattin kendi kaydi
            m = json.load(open(os.path.join(o, vid + ".meta.json")))
            n = m["frames"] if m["ok"] else -1
        return not k.get("hata") and len(L) == n and all("dec" in x for x in L)
    except (IOError, ValueError, KeyError):
        return False


if __name__ == "__main__":
    for v in sys.argv[3:]:
        if not tam(sys.argv[1], sys.argv[2], os.path.splitext(os.path.basename(v))[0]):
            print(v)
