# -*- coding: utf-8 -*-
"""Motorun yayincininkiyle ayni sonucu verdiginin denetimi.

Basvuru: github.com/lutr0/openchoice v2.0.0, results/v2/local_server_verify_compact_v2.json (ayni GGUF dosyasi, islemci,
suffix_nc + fast2) ve istegi ureten scripts/verify_local_server.py. Istem ve okuma: openchoice/qev_prompt.py, views.py, readout.py.
  python3 basvuru_denetimi.py --model X.gguf --yari 0|1
"""
import argparse
import math
import sys

import numpy as np

import karar as K

DURUM = ("Customer ticket #48192: I was billed twice on November 3 for my annual Pro plan "
         "($240 x 2 on Visa ending 4019). Please refund the duplicate charge right away.")
YOL = [("billing", "Duplicate charges, invoices, and card refunds."), ("technical", "Application crashes and API bugs."),
       ("security", "Suspected compromised credentials.")]
IADE = [("yes", "The customer explicitly asks for a refund."), ("no", "The customer does not ask for a refund.")]
ACIL = [("level 0", u"Low \u2014 routine inquiry"), ("level 1", u"Medium \u2014 non-blocking billing question"),
        ("level 2", u"High \u2014 duplicate charge requiring prompt refund")]
BASVURU = {"billing": 0.9999307078469075, "technical": 7.704808303786401e-06, "security": 6.158734478873361e-05,
           "refund_requested": 0.9996241803290538, "0": 0.015239856884920487, "1": 0.031368841753146276, "2": 0.9533913013619333}


def soru(bas, metin, sec):
    h = K.HARF[:len(sec)]
    return ("%s %s\n\nOptions:\n%s\n\nAnswer with one letter: %s." %
            (bas, metin, "\n".join("%s. %s: %s" % (a, n, d) for a, (n, d) in zip(h, sec)), ", ".join(h))) + K.SON


def lsm(z):
    z = np.asarray(z, float)
    return z - (z.max() + math.log(np.exp(z - z.max()).sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--yari", type=int, required=True)
    a = ap.parse_args()
    km = K.KararMotoru(a.model, yari=a.yari)
    km.onek(K.BAS)
    Q = "Question:", "Which support queue should handle this ticket?", "Is the customer requesting a refund?"
    M3 = [soru(Q[0], Q[1], YOL), soru(Q[0], Q[1], YOL[::-1]), soru("Rate the state:", "Rate urgency of this ticket.", ACIL)]
    M2 = [soru(Q[0], Q[2], IADE), soru(Q[0], Q[2], IADE[::-1])]
    S3, S2 = km.sorular(M3, 3), km.sorular(M2, 2)
    l3, z3, t = km.karar(DURUM, S3)
    l2, z2, _ = km.karar(DURUM, S2)
    nb, ns = km.onek_tok + t["ozet_tok"], S3["tok"] + S2["tok"]
    tam = len(km.tok(K.BAS + DURUM + "\n</state>\n\n"))
    print("belirtec: onek %d (butun halinde %d, basvuru 91), soru %d (basvuru 326)" % (nb, tam, ns))
    p = np.exp(lsm((lsm(l3[0]) + lsm(l3[1])[::-1]) / 2))
    m = 0.5 * ((l2[0, 0] - l2[0, 1]) - (l2[1, 0] - l2[1, 1]))
    s = np.exp(lsm(l3[2]))
    biz = {"billing": p[0], "technical": p[1], "security": p[2], "refund_requested": 1 / (1 + math.exp(-m)), "0": s[0], "1": s[1], "2": s[2]}
    lojit = lambda q: math.log(q / (1 - q))  # noqa: E731
    en = 0
    for k in BASVURU:
        d = lojit(min(max(biz[k], 1e-9), 1 - 1e-9)) - lojit(BASVURU[k])
        en = max(en, abs(d))
        print("%-18s basvuru %.6f  motorumuz %.6f  logit farki %+.3f" % (k, BASVURU[k], biz[k], d))
    ok = nb == tam == 91 and ns == 326
    print("yari %d: belirtec %s, en buyuk logit farki %.3f, en buyuk olasilik farki %.4f" %
          (a.yari, "AYNI" if ok else "FARKLI", en, max(abs(biz[k] - BASVURU[k]) for k in BASVURU)))
    km.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
