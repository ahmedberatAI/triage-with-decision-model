# -*- coding: utf-8 -*-
"""Kavram cumlesi deneyinin tanimlari (ON_KAYIT.md, 29 Aralik). Sozlesme cumlesi nesnenin adini soylemez; hangi nesnelerin kapsandigini
model bilmelidir. Uyeler ve ilgisiz nesneler COCO siniflaridir; ilgisiz kume, anlamca uzak baska bir kavramin uyeleridir (her kavram bir kez kullanilir).
Disarida birakilanlar: mouse (hayvan/aygit belirsizligi), hair_drier, frisbee, teddy_bear, kite, orange/broccoli/carrot/donut (kume boyu)."""
import re

KAVRAM = [  # kisa ad, (Ingilizce tur adi, cumle), (Turkce tur adi, cumle), uyeler, ilgisiz kavram
    ("hayvan", ("animal", "an animal is on the walkway; animals are not allowed here"),
     ("hayvan", "yaya yolunda bir hayvan var; buraya hayvan giremez"), ("dog", "cat", "horse", "sheep", "cow", "bird"), "mobilya"),
    ("silah", ("possible weapon", "a person carries something that could be used as a weapon"),
     ("olası silah", "bir kişi silah olarak kullanılabilecek bir şey taşıyor"), ("knife", "baseball_bat", "scissors"), "yiyecek"),
    ("yiyecek", ("food", "food has been brought onto the walkway; eating is not allowed here"),
     ("yiyecek", "yaya yoluna yiyecek getirilmiş; burada yemek yenmez"), ("banana", "apple", "sandwich", "pizza", "hot_dog", "cake"), "elektronik"),
    ("icecek", ("drink", "a drink or something to drink from is on the walkway; drinks are not allowed here"),
     ("içecek", "yaya yolunda bir içecek ya da içecek kabı var; buraya içecekle girilmez"), ("bottle", "wine_glass", "cup"), "hayvan"),
    ("spor", ("athletic gear", "a person has brought gear for athletics or games; this is not allowed here"),
     ("spor malzemesi", "bir kişi spor ya da oyun malzemesi getirmiş; buna burada izin yok"),
     ("sports_ball", "tennis_racket", "baseball_glove", "skis", "snowboard", "surfboard"), "ev_aleti"),
    ("elektronik", ("electronic device", "an electronic device has been left lying on the walkway"),
     ("elektronik cihaz", "yaya yolunda bırakılmış bir elektronik cihaz var"), ("laptop", "cell_phone", "tv", "keyboard", "remote"), "spor"),
    ("mobilya", ("furniture", "a piece of furniture is blocking the walkway"),
     ("mobilya", "bir mobilya yaya yolunu kapatıyor"), ("chair", "couch", "bed", "dining_table"), "icecek"),
    ("ev_aleti", ("dumped appliance", "a household appliance has been dumped on the walkway"),
     ("atılmış ev aleti", "yaya yoluna bir ev aleti atılmış"), ("refrigerator", "oven", "microwave", "toaster"), "silah"),
]
UYE = {k[0]: k[3] for k in KAVRAM}
DUR = set("a an the or and is are be been has have at on in of to for from with it this that not only here way".split())


def kok(w):
    return w[:-1] if w.endswith("s") and len(w) > 4 and w != "glass" else w


def sozcukler(t):
    return {kok(w) for w in re.findall(r"[a-zçğıöşü]+", t.lower().replace("_", " "))} - DUR


def ad_eslestir(nesneler, uyarilar):
    """En yalin rakip: nesne sinifinin adindaki bir sozcuk uyari cumlesinde geciyorsa o uyari"""
    for n in nesneler:
        for ad, tanim in uyarilar.items():
            if sozcukler(n) & sozcukler(ad + " " + tanim):
                return ad
    return None


def denetle():
    assert sorted(k[4] for k in KAVRAM) == sorted(UYE), "her kavram ilgisiz kume olarak bir kez"
    for ad, en, tr, uye, ilgisiz in KAVRAM:
        assert not set(uye) & set(UYE[ilgisiz])
        for t, c in (en, tr):
            for u in uye:
                assert ad_eslestir([u], {t: c}) is None, (u, c)
    return True


if __name__ == "__main__":
    print(denetle(), {k: len(v) for k, v in UYE.items()})
