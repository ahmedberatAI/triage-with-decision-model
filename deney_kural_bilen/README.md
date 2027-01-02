# Son düzen: kalibre kurallar ve uyuyan karar modeli

Kayıtlarda kısa adlar geçer: **R0** hazır kurallar, **R0A** hedef sahada sıkılmış hazır kurallar, **T0** kalibre kurallar, **T1** kural ve model puanının toplamı (ilk düzen, bırakıldı), **S30e** karar modeli tek başına, **Ce** bulut modelinin yazdığı kurallar, **Msde** benzetimle eğitilen küçük ağ, **M** son düzen (T0; kuralı olmayan tür için karar modeli).

| Ne | Dosya |
|---|---|
| Deney kaydı, geliştirme | [`KAYIT.md`](KAYIT.md) |
| Deney kaydı, IITB-Corridor sınaması ve kart | [`dogrulama/KAYIT.md`](dogrulama/KAYIT.md) |
| Bağımsız denetim | [`dogrulama/denetci/denetim.md`](dogrulama/denetci/denetim.md) |
| Kalibrasyon: puanı nadirliğe çevirme, eşik | `nadirlik.py`; kalibre sınırlar `sinirlar.py`, `sinirlar.json` |
| Son düzen (M) ve cümleyle eklenen tür | `m_duzeni.py`, `cumle_t1.py` |
| Geliştirme ve üç küçük saha sonuçları | `puanla.py`, `t1_gelistirme.json`, `t1_yeni.json` |
| IITB-Corridor: saha sözleşmesi, kollar, tek puanlama | `dogrulama/iitb.json`, `kollar.py`, `puan.py`, `sonuc.json` |
| Etiketler açıldıktan sonra eklenenler | `dogrulama/ek2.py` (eşit yanlış uyarı), `ek3.py` (hiç susmayan taban), `kucuk_ag.py` (küçük ağ) |
| Kartta canlı düzen ve özet | `kart/canli_t1.py`, `kart/m_duzeni_cekirdek.py`, `kart/ozet.json` |
| Denenip bırakılan istem (sözle yazılmış bulgular) | `tasarim/`, `ekip/` |

Raporun tabloları `rapor/t1_uret.py`, şekilleri `rapor/sekil/t1_sekil.py`, sayı denetimi `rapor/t1_denetim.py` ile üretilir. Puanlama betikleri veri kümesinin videolarını ve etiketlerini ister; ikisi de burada dağıtılmaz. Kartı ve bilgisayarı birbirine bağlayan kopyalama betikleri çıkarılmıştır.
