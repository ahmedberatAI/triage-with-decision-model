
## 24 Aralık @SAAT@: DONDURMA (UCSD, BEHAVE ve CAVIAR'ın etiketleri kapalı; bu kayıttan sonra açılacak)

Bütün kollar üç kümede karar verdi; kararlar, kurallar, istemler, sözleşmeler, eşikler ve betikler aşağıdaki listeyle donduruldu.

**Liste:** `kurallar/dondurma_ozetleri.txt`, @SAYI@ dosya, listenin SHA-256 özeti `@OZET@`.

**Birincil soru.** Önerilen sistem (SC30: C kuralları + eğitimsiz karar modeli, eşik 0,47) etiketsiz kurulumda yaygın rakipten (hazır kurallar; bu üç kümede R0A = R0) daha iyi mi? Ölçü: üç kümenin olay F1'lerinin düz ortalaması; fark, bir dakikalık bölümlerin eşleştirilmiş yeniden örneklenmesi (2.000).

**Nasıl yazılacak.** Farkın %95 aralığının alt sınırı sıfırın üstündeyse "daha iyi"; aralık sıfırı içeriyorsa "fark gösterilemedi"; üst sınır sıfırın altındaysa "geride". "Karar modeli yazılan kurallara katkı veriyor" cümlesi ancak SC30 - C farkı hem C 0,5 eşiğindeyken hem etiketsiz eşiğindeyken (Ce) sıfırın üstündeyse yazılır. Kümeler tek tek de verilir; sonuç ne çıkarsa çıksın rapora girer ve test yinelenmez.

**Kollar.** Etiketsiz: R0, R0A, C, Ce, C-T, S0, S0+, S0+e, KD, KDe, S30e, SC30e, SC0e, HEP (hiç susmayan). Benzetim sahnesiyle eğitilmiş (sahadan etiket yok): SC4e, Ms, Msde. ShanghaiTech etiketiyle ayarlanıp taşınan: D, R, Rortak, M. Yalnız UCSD'de (kameranın olaysız kaydını isteyenler): NKe, He@OK@.

**İkincil karşılaştırmalar** (`temiz_son.sh` içindeki `--cift` listesi): SC30e ile C, Ce, R, Rortak, M, D, Ms, Msde, S30e, SC0e, SC4e, KDe, HEP; S30e ile R0A ve Ce. İkincil sonuçlar için çoklu karşılaştırma düzeltmesi yapılmadı; raporda ikincil diye anılır. 10.48 planındaki eşit yanlış uyarı sınırı ölçüsü de ikincildir: `butce_duyarlik.py --hedef ucsd caviar`, sınırlar 10, 5 ve 2 dk/saat, hem taşınan hem sahanın kendi olaysız kaydından bulunan eşikle.

**Düşen kollar.** S1: benzetim üretecindeki bir doğruluk hatası eğitim verisini bozmuştu, yerini S4 aldı; yeni kümelerde koşulmadı. C-T'nin eşiği bulundu ama ürün adayı değil. NWPU Campus kullanılmadı.@OKNOT@

**Etiketlerin kaynağı (dondurmadan sonra alınacak).** UCSD: arşivin içindeki `UCSDped1.m`, `UCSDped2.m`. BEHAVE: `markup.txt` (Edinburgh Üniversitesi, BEHAVEDATA/INTERACTIONS). CAVIAR: kliplerin XML dosyaları (Edinburgh Üniversitesi, CAVIARDATA1). Etiketten olaya çeviri `labels_yeni.py`'de, etiketler görülmeden yazıldı ve listede dondurulu.
