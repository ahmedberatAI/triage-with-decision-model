# -*- coding: utf-8 -*-
"""SW kollari icin WSP oturum sunucusu (rapor IV-C). Yazar dil modeli yalnizca buradaki komutlarla calisir.

Kurallar burada uygulanir: gradyan yok; puanlama en cok 50, dogrulama en cok 5; geri bildirim yalnizca egitim bolmesinden
secilen sabit videolardan; test bolmesi hic acilmaz; her komut ve yanit oturum klasorunde saklanir; kontrol kumesinde
(JevBench'in sabit 77 sorusu) taban modelin 3 sorudan fazla altina dusen duzenleme "kabul" edilemez.

  python3 wsp_sunucu.py --model X.gguf --oturum ~/proje/wsp/opus_1       (sunucu; durdurmak icin 'kapat' komutu)
Komut dosyasi: OTURUM/komut/NNN.json  -> yanit: OTURUM/yanit/NNN.json   (wsp_istemci.py bunu yapar)
"""
import argparse
import glob
import json
import os
import time
import traceback

import numpy as np

import common as C
import etiketsiz_deger as D
import jevbench_denetimi as J
import karar as K
import s0_kos as S0
import wsp_tezgah as W

PUAN_BUTCE, DOGRULA_BUTCE, KONTROL_PAY = 50, 5, 3


class Sunucu(object):
    def __init__(self, a):
        import labels as LB
        self.kok = os.path.expanduser(a.oturum)
        for d in ("komut", "yanit", "dosya"):
            os.makedirs(os.path.join(self.kok, d), exist_ok=True)
        self.fps, self.adim, self.gec = 24, 36, int(round(a.gecikme_ms * 24 / 1000.0))
        b = C.load_json(os.path.join(C.SONUC, "etiketsiz", "shanghaitech_bolme.json"))
        self.dog = sorted(b["val"])
        W_ = [json.loads(l) for l in open(os.path.join(C.SONUC, "etiketsiz", "shanghaitech_ozet.jsonl"), encoding="utf-8")]
        self.pen = {}
        for w in W_:
            if w["f"] % self.adim == self.adim - 1 and w["vid"] in set(b["train"]) | set(b["val"]):
                self.pen.setdefault(w["vid"], []).append(w)
        # uygulama kumesi: sabit tohumla karistirilan egitim videolari, yaklasik 300 pencere olana kadar
        tr = sorted(b["train"])
        np.random.RandomState(0).shuffle(tr)
        self.uyg, n = [], 0
        for v in tr:
            if n >= a.pencere:
                break
            self.uyg.append(v)
            n += sum(not w["bos"] for w in self.pen.get(v, []))
        self.uyg.sort()
        assert not (set(self.uyg) | set(self.dog)) & set(b["test"])
        self.E = {v: LB.load_labels("shanghaitech", v) for v in self.uyg + self.dog}
        self.jev = J.yukle()[::3]
        self.t = W.Tezgah(a.model, n_ctx=8192, n_ubatch=2048)
        self.t.sozlesme("shanghaitech")
        self.durum_y = os.path.join(self.kok, "durum.json")
        self.durum = C.load_json(self.durum_y) if os.path.exists(self.durum_y) else {"puanla": 0, "dogrula": 0, "taban": {}, "gecmis": []}
        self.duzen_ad = "taban"

    # --- olcum
    def _kos(self, V):
        S, P = {}, []
        for v in V:
            T = len(self.E[v]["anom"])
            s = np.zeros((T, len(self.t.turler)), np.float32)
            for w in self.pen.get(v, []):
                p = np.zeros(len(self.t.turler)) if w["bos"] else self.t.sor(w["ozet"])[0][1:]
                s[min(w["f"] + self.gec, T):] = p
                P.append((v, w, p))
            S[v] = s
        r = D.degerlendir(S, {v: self.E[v] for v in V}, "shanghaitech", self.fps, n_boot=0)
        g = {k: {"olay": x["olay"], "yakalama": x["yakalama"], "kesinlik": x["kesinlik"], "f1": x["f1"], "yanlis_uyari_dk_saat": x["ya_dk"]}
             for k, x in r["grup"].items() if k in ("hepsi", "turlu", "varlik", "kinematik", "algi_agir", "varlik+kinematik")}
        return g, P

    def _hatalar(self, P, n):
        """En guvenli yanlis alarmlar ve en guvenli kacirmalar (pencere duzeyinde), iz ozetleriyle."""
        ya, ka = [], []
        for v, w, p in P:
            if w["bos"]:
                continue
            y, i = self.E[v], w["f"]
            c = y["cats"][max(i - 23, 0):i + 1].max(0)
            an = y["anom"][max(i - 23, 0):i + 1].max() > 0
            tur = [t for k, t in enumerate(y["cat_names"]) if c[k] > 0]
            j = int(np.argmax(p))
            if not an and p[j] >= 0.5:
                ya.append((float(p[j]), {"verilen": self.t.turler[j], "p": round(float(p[j]), 3), "ozet": w["ozet"]}))
            elif tur and p.max() < 0.5:
                ka.append((float(1 - p.sum()), {"olmasi_gereken": tur, "p_uyari_yok": round(float(1 - p.sum()), 3), "ozet": w["ozet"]}))
        return {"yanlis_alarm_penceresi": len(ya), "kacan_pencere": len(ka),
                "yanlis_alarmlar": [x for _, x in sorted(ya, key=lambda q: -q[0])[:n]], "kacanlar": [x for _, x in sorted(ka, key=lambda q: -q[0])[:n]]}

    def _kontrol(self):
        t = self.t
        eski = (t.turler, t.S, t._sz)
        t.onek(K.BAS)

        def sor(d, q, n):
            return np.concatenate([t.karar(d, t.sorular([s], n))[0] for s in q])
        r = J.sina(sor, self.jev)
        t.turler, t.S, t._sz = eski
        t.yenile()
        return {"dogru": r["tek"], "soru": len(self.jev)}

    # --- komutlar
    def bilgi(self, k):
        from collections import OrderedDict
        ad = OrderedDict()
        for i in (0, 3):
            for s in ("attn_norm.weight", "attn_q.weight", "attn_k.weight", "attn_v.weight", "attn_qkv.weight", "attn_output.weight", "attn_gate.weight",
                      "ffn_norm.weight", "ffn_gate.weight", "ffn_up.weight", "ffn_down.weight"):
                x = self.t.tensor("blk.%d.%s" % (i, s))
                if x:
                    ad["blk.%d.%s" % (i, s)] = x
        return {"katman": 32, "tam_dikkat_katmanlari": [i for i in range(32) if i % 4 == 3], "ornek_tensorler": ad, "turler": self.t.turler,
                "uygulama": {"video": len(self.uyg), "pencere": sum(len(self.pen.get(v, [])) for v in self.uyg)}, "dogrulama": {"video": len(self.dog)},
                "kalan": {"puanla": PUAN_BUTCE - self.durum["puanla"], "dogrula": DOGRULA_BUTCE - self.durum["dogrula"]}, "etkin_duzenleme": self.duzen_ad}

    def aktivasyon(self, k):
        """{'ozetler': [...], 'dugumler': ['l_out-20', ...], 'dosya': 'a.npz'} -> her ozet icin vektorler dosyaya yazilir"""
        d, H = list(k["dugumler"]), {}
        assert len(k["ozetler"]) <= 200 and len(d) <= 32
        P = []
        for o in k["ozetler"]:
            p, _, h = self.t.sor(o, dugumler=d)
            P.append([round(float(x), 4) for x in p])
            for a in d:
                H.setdefault(a, []).append(h[a])
        y = os.path.join(self.kok, "dosya", os.path.basename(k["dosya"]))
        np.savez_compressed(y, P=np.array(P), **{a: np.stack(v) for a, v in H.items()})
        return {"dosya": y, "turler": ["none"] + self.t.turler, "P": P if len(P) <= 20 else "dosyada"}

    def harfler(self, k):
        """Cevap harflerinin cikis matrisi satirlari ve cikis normu -> dosya/harfler.npz (sira: A = none, B.. = turler)"""
        n = len(self.t.turler) + 1
        U = self.t.satirlar("output.weight", [self.t.tok(K.HARF[i])[0] for i in range(n)])
        g = self.t.agirlik1("output_norm.weight")
        y = os.path.join(self.kok, "dosya", "harfler.npz")
        np.savez_compressed(y, U=U, norm=g, turler=np.array(["none"] + self.t.turler))
        return {"dosya": y, "sekil": list(U.shape)}

    def agirlik(self, k):
        """{'tensor': ad} -> matris FP16 olarak dosya/agirlik_<ad>.npy (en cok 6 dosya durabilir)"""
        t = self.t.tensor(k["tensor"])
        assert t and t["tur"] in ("F16", "F32") and len(glob.glob(os.path.join(self.kok, "dosya", "agirlik_*.npy"))) < 6
        y = os.path.join(self.kok, "dosya", "agirlik_%s.npy" % k["tensor"])
        np.save(y, self.t.agirlik(k["tensor"]).astype(np.float16))
        return {"dosya": y, "satir_cikti": t["cikti"], "sutun_girdi": t["girdi"]}

    def duzenle(self, k):
        """{'dosya': 'duzen.npz'} ya da {'dosya': null} (taban)"""
        self.t.geri()
        n, self.duzen_ad = 0, "taban"
        if k.get("dosya"):
            y = os.path.join(self.kok, "dosya", os.path.basename(k["dosya"]))
            n, self.duzen_ad = self.t.uygula(y), os.path.basename(y)
        self.t.yenile()
        return {"etkin": self.duzen_ad, "rank1_sayisi": n}

    def _olc(self, ad, V, k):
        g, P = self._kos(V)
        r = {"duzenleme": self.duzen_ad, "sonuc": g}
        r.update(self._hatalar(P, int(k.get("ornek", 6))))
        if self.duzen_ad == "taban":
            self.durum["taban"][ad] = g
        r["taban"] = self.durum["taban"].get(ad)
        return r

    def puanla(self, k):
        if self.durum["puanla"] >= PUAN_BUTCE:
            return {"hata": "puanlama butcesi bitti"}
        self.durum["puanla"] += 1
        r = self._olc("puanla", self.uyg, k)
        r["kalan"] = PUAN_BUTCE - self.durum["puanla"]
        return r

    def dogrula(self, k):
        if self.durum["dogrula"] >= DOGRULA_BUTCE:
            return {"hata": "dogrulama butcesi bitti"}
        self.durum["dogrula"] += 1
        k = dict(k, ornek=0)
        r = self._olc("dogrula", self.dog, k)
        r["kalan"] = DOGRULA_BUTCE - self.durum["dogrula"]
        return r

    def kontrol(self, k):
        r = self._kontrol()
        if self.duzen_ad == "taban":
            self.durum["taban"]["kontrol"] = r
        t = self.durum["taban"].get("kontrol")
        r = dict(r, duzenleme=self.duzen_ad, taban=t, gecti=None if t is None else r["dogru"] >= t["dogru"] - KONTROL_PAY)
        return r

    def calis(self):
        print("WSP_HAZIR", json.dumps(self.bilgi({})["uygulama"]), flush=True)
        while True:
            for y in sorted(glob.glob(os.path.join(self.kok, "komut", "*.json"))):
                c = os.path.join(self.kok, "yanit", os.path.basename(y))
                if os.path.exists(c):
                    continue
                t0 = time.time()
                try:
                    k = json.load(open(y, encoding="utf-8"))
                    if k.get("komut") == "kapat":
                        json.dump({"tamam": True}, open(c, "w"))
                        self.t.close()
                        return
                    if k.get("komut") not in ("bilgi", "aktivasyon", "harfler", "agirlik", "duzenle", "puanla", "dogrula", "kontrol"):
                        r = {"hata": "bilinmeyen komut: %r" % k.get("komut")}
                    else:
                        r = getattr(self, k["komut"])(k)
                except Exception as e:  # noqa
                    r = {"hata": repr(e), "iz": traceback.format_exc()[-800:]}
                r["sure_s"] = round(time.time() - t0, 1)
                self.durum["gecmis"].append({"dosya": os.path.basename(y), "komut": k.get("komut") if isinstance(k, dict) else None, "duzenleme": self.duzen_ad,
                                             "f1": (r.get("sonuc") or {}).get("hepsi", {}).get("f1"), "sure_s": r["sure_s"]})
                C.save_json(self.durum_y, self.durum)
                json.dump(r, open(c + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                os.replace(c + ".part", c)
            time.sleep(0.3)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--oturum", required=True)
    ap.add_argument("--pencere", type=int, default=300)
    ap.add_argument("--gecikme-ms", type=float, default=1098)
    Sunucu(ap.parse_args()).calis()
