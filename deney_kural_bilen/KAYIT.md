> Herkese açık kopya. Yerel yollar, cihaz adı ve proje sahibini anan ifadeler sadeleştirildi; saatler, tanımlar, sayılar ve kararlar özgün kayıtla aynıdır. Bu yüzden yol içeren birkaç dosyanın SHA-256 özeti buradaki kopyayla tutmaz.

# Kuralları bilen karar modeli: deney kaydı

Bu klasör rapordan sonra yapılan ek bir deneydir. Rapordaki sayıların dayandığı `sonuclar/` ve `kod/ON_KAYIT.md` değiştirilmez.

## 1 Ocak 2027, 22.50: tasarım (hiçbir sonuç görülmeden)

**Soru.** Dış dil modeli (Claude) tamamen çıkarılsa, hazır kuralları bilen karar modeli algılayıcının ölçümlerini bu kurallara göre değerlendirse sonuç ne olur?

**Değişmeyenler.** Algılayıcı ve takipçi dökümleri, OpenChoice v2 Compact 9B (eğitimsiz), sözleşmeler, JSON özet, okuma kılavuzu, 1,5 s karar aralığı, 1,098 s gecikme, puanlama betikleri. Kurallar `kod/rules.py` içindeki hazır kurallardır (sahaya göre ayarlanmamış, dış model yazmamış).

**Kollar**
- **KB1, kuralı metin olarak bilen model:** her uyarı türünün cümlesine hazır kuralın sayısal sınırı yazıyla eklenir. Karşılaştırmayı model yapar.
- **KS1, kuralın sonucunu da okuyan model (asıl aday):** KB1'e ek olarak özetin altına, programın hesapladığı kural sonuçları yazılır (son 1,5 s içinde sınır aşıldı mı, ne kadar sürdü, sınırın yüzde kaçına gelindi). Son kararı ve puanı model verir.
- **KO1, onay:** hazır kural uyarı verir, kuralları görmeyen model (S30) onaylar. Son 2,6 s içinde kural tetiklenmediyse puan 0, tetiklendiyse S30'un puanı. Yeni model kararı gerekmez.

İstem metni bir kez yazılır; sonuca bakıp değiştirilmez. Kuralı olmayan türlerde (el arabası, bırakılan çanta) "no rule" yazar.

**Eşik.** Öteki kollarla aynı kural: ShanghaiTech ve Avenue'nun olaysız kayıtlarında ortalama yanlış uyarı en çok 10 dk/saat; yeni sahalara aynen taşınır.

**Karşılaştırmalar (olay F1, %95 aralık, 2000 yeniden örnekleme).** KS1 ile: S30 (aynı model, kural bilgisi yok), R0A ve R0 (yalnız hazır kurallar), C (dış modelin yazdığı kurallar, eşik 0,39). KB1 ve KO1 ikincildir.

**Yorum kuralı.** Farkın aralığı bütünüyle sıfırın üstündeyse "daha iyi", altındaysa "geride", sıfırı içeriyorsa "ayırt edilemedi" yazılır. Dış modelin yerini tuttuğu ancak iki küme grubunda da KS1 − C farkı −0,02'den kötü değilse söylenir.

**Sınır.** Beş kümenin etiketleri daha önce açılmıştır ve tasarım onlara ait sonuçlar bilinerek kurulmuştur. Bu yüzden sonuç keşif niteliğindedir, bağımsız bir kanıt değildir.

**Denetim.** Aynı betik, kural eklenmeden çalıştırıldığında kayıtlı S30 kararlarını yeniden vermelidir.

## 1 Ocak 2027, 22.49: ilk taslak durduruldu

Yukarıdaki tasarım koşulmadı; model hiç yüklenmedi, hiçbir sonuç görülmedi. Proje sahibinin isteğiyle önce literatür, mevcut hataların çözümlemesi ve tasarım eleştirisi yapılacak; kesin tasarım bundan sonra buraya yazılacak. Tasarım için yalnız geliştirme kümelerinin (ShanghaiTech, Avenue) sonuçlarına bakılacak.

## 1 Ocak 2027, 23.04: kesin tasarım (hiçbir yeni model kararı ve hiçbir yeni puan görülmeden)

İlk taslaktaki KB1, KS1 ve KO1 **koşulmayacak**; nedenleri `ekip/3_mimari.md` 1. bölümde. Yerine iki ayrı düşünce sınanır. Hiçbirinde bulut modeli yoktur.

**Üç şerit (`ekip/3_mimari.md` 3. bölüm, olduğu gibi).**
- **U0:** yalnız G şeridi. Sınırları olaysız kayıtla yeniden ayarlanmış, temiz görülen kişileri sayan hazır kurallar. Model yok.
- **U1:** G + H + Y. Model yeni istemi (sözle yazılmış bulgular) okur.
- **U2:** U1 ile aynı, ama model kararları eski istemden (kayıtlı S30).
- **U3:** U1 ile aynı, ama model kararları aynı videoda yarım video boyu kaydırılmış. Denetim kolu.

**Nadirlik toplamı (`ekip/2_hata_analizi.md`).** Puan = −ln(q_kural) − ln(q_model); q, olaysız kayıtta en az bu kadar yüksek puanın görülme oranıdır (taban 0,001).
- **T1:** hazır kurallar + S30. Nadirlik tabloları iki geliştirme sahasının olaysız kaydından **bir kez** çıkarılır, sahalar eşit ağırlıkta; yeni sahaya aynen taşınır. Kural tarafı tür başına tablo kullanır; olaysız geliştirme kaydında bulunmayan tür için o tür hesaba girmez.
- **T2:** T1 ile aynı, ama model tarafı U1'in yeni istemi.
- Ekibin bulduğu 0,802, tabloyu her sahanın kendi kaydından çıkarıyordu ve 29 denemenin en iyisiydi. T1 bunun taşınabilir hâlidir; aynı sayıyı vermesi beklenmez.

**Eşik.** Bütün kollarda aynı: iki geliştirme sahasının olaysız kaydında ortalama en çok 10 dk/saat; yeni sahalara aynen taşınır.

**Önkoşul.** Bayrak çevirme sınaması (3_mimari 6.1, 240 karar). Başarısızsa U1'in H şeridi kapatılır ve böyle yazılır. İstem sonuca bakılarak değiştirilmez.

**Karşılaştırma.** Olay F1, %95 aralık, 2000 yeniden örnekleme. Kümeler: geliştirme (ShanghaiTech, Avenue) ve daha önce açılmış üç saha (UCSD, BEHAVE, CAVIAR). Referanslar: R0, R0A, S30e, Ce (bulutun yazdığı kurallar), Msde.
1. U1 − U0: karar modeli bilinen türlerde katkı veriyor mu?
2. U1 − U3: kazanç kararın içeriğinden mi?
3. U1 − U2 ve T2 − T1: kuralları sözle bilmek işe yarıyor mu?
4. U0, U1, T1, T2 − Ce: bulutun yerini tutuyor mu? Tutuyor denmesi için üç sahadaki farkın aralığının alt ucu −0,02'nin üstünde olmalı.

**Okuma.** Aralık sıfırı içeriyorsa üstünlük yazılmaz. Altı kol denendiği her sonuçta belirtilir. Beş kümenin etiketleri açık olduğu için sonuçlar **keşif** niteliğindedir; seçilen tasarım ancak hiç açılmamış bir kümede doğrulanabilir.

## 1 Ocak 2027, 23.12: dondurma (yeni model kararı ve puan görülmeden)

Küçük düzeltme: tasarım tablosundaki fırlatma sınırı T = 1,00 yuvarlama hatasıydı; yazılı kural 1,05 veriyor. BEHAVE pencerelerinin yalnız %4'ü modele gidiyor; değiştirilmedi.

```
89e48ee6c7b555b839f16a8c2de7940943755108aa4de06bdc36f4bf874a68f4  nadirlik.py
0709a4a06092bfdfe869914b72922b23a7255a2cff17abfee47068d15ee5f80c  model_kos.py
52509fd6ca98870989c176f29a1610de0ef66051fd9d0d8c8a13266cb723ab2b  puanla.py
970850279c0dcf73708e0c4c8eccdcb411af66f4cb13772939f52cea0f47bea6  kural_bilen_pc_kos.py
5ef7d3aa7eebf0b84ac38c9201623720567dfca8bae333e016bf78476d0b1490  tasarim/bulgu.py
0b3fc4eae50d5133d92fcd5e98b59e212d2f5b5df839f2185e310c0faee1c600  tasarim/kanit.py
0110cba4ed93b8d3846220222871a44f54e22af948c3fdff008ec515b17d80ad  tasarim/ortak.py
6413964f3652a412dddd5e865ab0c91a6b73b427a9f1478965e3ceee332895f0  tasarim/serit.py
efda0f88374c430b9b0a101c25eed8fb07c9780abbac0900fb1a32bfab4a4a34  tasarim/test.py
271712fede195f4f4dafd551c835d30c0389db9482ad1ced63c4e1dd3d31507d  tasarim/girdi/avenue.jsonl
3ccee9adf24c8e7f41797f38192afc02c5154bf7bc7bee68900d581bbb4c497c  tasarim/girdi/avenue_istem.json
d5c61bfa7e6a68d7f2129e1e3f0dc74e4ed0c56589f1e91a616984c1a17784c7  tasarim/girdi/avenue_normal.jsonl
3ccee9adf24c8e7f41797f38192afc02c5154bf7bc7bee68900d581bbb4c497c  tasarim/girdi/avenue_normal_istem.json
bbb01dc3b2e66acfd50e53bdcfd1e7defc04165ab1ac5c541061a2b896d9ef9d  tasarim/girdi/behave.jsonl
09e7065738f70a678e6c30ba657a8e3bfe581d1d9de287bdd55ed0eed27b734f  tasarim/girdi/behave_istem.json
e6672df17ad78258db9c4dea7d57cb8b3464d3585e3a7a67825e3677bbd03e74  tasarim/girdi/caviar.jsonl
6fef10b5fb29359ef31adad34e4f99ffc4105e7b8022e963a9b3829b70be92f2  tasarim/girdi/caviar_istem.json
2b1b727766b67c28fcbde38cfd43ebdcf9e1516bc7cf03caa305506ee9b6fe2a  tasarim/girdi/caviar_normal.jsonl
6fef10b5fb29359ef31adad34e4f99ffc4105e7b8022e963a9b3829b70be92f2  tasarim/girdi/caviar_normal_istem.json
abbfd48640559307ecd51c3b50771c30ba7772783237b63d2696ec535a79e77a  tasarim/girdi/cevir.jsonl
7406cef5aabfc9ebe1fd9fb82743e065df9721f3ebcc07ce9140997ac5fdbdeb  tasarim/girdi/shanghaitech.jsonl
21c1f1ad242b7a2e25c984a488f2f6dd8a0491deb05915babead9643380e6386  tasarim/girdi/shanghaitech_istem.json
3f7f4832ca4e656c7a55dbed143ab7ad163f4b0a8dff3df2f6e63d9ed4adbd11  tasarim/girdi/shanghaitech_normal.jsonl
21c1f1ad242b7a2e25c984a488f2f6dd8a0491deb05915babead9643380e6386  tasarim/girdi/shanghaitech_normal_istem.json
da7ea6059b3b241b251f8632c24f0f6e21fc647e9f83993daaaf70e633f486bc  tasarim/girdi/ucsd.jsonl
1f455b5eb99d8a0970768f35494db4a5cbf3971cb879ad2dce66b27c85b2fa06  tasarim/girdi/ucsd_istem.json
1b59d99b3c190896af71ba5a815ccc3e9c5bafdb5e135968babedd7988b89fd5  tasarim/girdi/ucsd_normal.jsonl
1f455b5eb99d8a0970768f35494db4a5cbf3971cb879ad2dce66b27c85b2fa06  tasarim/girdi/ucsd_normal_istem.json
```

- 23.12: bayrak çevirme sınaması geçti. K1 60/60 koşma; K2 düşüşü 5,45; K3 düşüşü 3,47 ve 60/60 bisiklet; K4 60/60 yok. H şeridi açık kalıyor.

- 23.17: U1, U3 ve T2 kuruldu (eşikler tasarim/esik_*.json); puanlama şimdi bir kez yapılıyor.

## 1 Ocak 2027, 23.18: puanlar görüldü (gelistirme.md, yeni.md)

Ortalama F1, geliştirme / üç saha: T1 0,814 / 0,725; T2 0,779 / 0,698; U2 0,772 / 0,624; U0 0,714 / 0,606; U1 0,708 / 0,564; U3 0,641 / 0,563. Referans: Ce 0,757 / 0,730; R0A 0,720 / 0,619; S30e 0,742 / 0,622; Msde 0,779 / 0,777.
- U1 − U0 −0,006 ve −0,041: aralıklar sıfırı içeriyor; üç şeritte modelin katkısı gösterilemedi. U1 − U2 −0,065 [−0,100; −0,036] ve −0,060: sözle yazılmış bulgular eski istemden iyi değil.
- T1 − R0A +0,094 [+0,057; +0,138] ve +0,106 [+0,041; +0,184]; T1 − S30e +0,071 [+0,026; +0,137] ve +0,103 [+0,030; +0,170].
- T1 − Ce +0,057 [+0,019; +0,103] ve −0,005 [−0,060; +0,040]: üç sahada ayırt edilemedi; önceden konan "yerini tutar" ölçütü (alt uç > −0,02) **sağlanmadı**.

**Sonradan eklenen denetimler (puanlar görüldükten sonra, keşif):** T0 = yalnız kural nadirliği, modelsiz; T1k = T1'de model puanları yarım video kaydırılmış; dar sınırlar (5, 2, 1 dk/saat); bağımsız yeniden hesap.

### Sonradan eklenen denetimlerin sonucu (23.20; ek_cozum.txt)

- Bağımsız hesap T1'i yeniden verdi: 0,813 / 0,725 (68/81 olay).
- **Modelin payı:** T0 (modelsiz nadirlik) 0,768 / 0,673. T1 − T0 geliştirmede +0,045 [+0,004; +0,098], üç sahada +0,052 [−0,017; +0,121]: yeni sahalarda katkı gösterilemedi.
- T1 − T1k geliştirmede +0,108 [+0,079; +0,150], üç sahada +0,024 [−0,044; +0,082].
- **Dar sınır, 5 dk/saat:** T1 0,763 / 0,714; C 0,644 / 0,606; T0 0,762 / 0,695. 2 ve 1 dk/saatte T0, T1'den iyi (üç saha 0,720 ve 0,646'ya 0,583 ve 0,494).
- T1 kartta koşulmadı. Model sürekli çalışacağı için GPU yükü bugünkü "model açık" durumundaki gibi olur. Cümleyle eklenen türlerde sınanmadı.

## 1 Ocak 2027, 23.47: T1 raporu için ek ölçümler (tanım, sonuç görülmeden)

**C1, cümleyle eklenen tür.** ShanghaiTech'te tekerlekli beş türün hazır kuralları çıkarılır; model, "tekerlekli bir şey" cümleli sözleşmeyi okur (kayıtlı K1 ve K1tr kararları). Puan T1 ile aynı: −ln(öteki türlerin kural nadirliği) − ln(model nadirliği); tablolar ve 4,435 eşiği **değiştirilmez**. Uyarı, modelin en olası türü eklenen cümleyse o türe yazılır. Ölçü: 99 olaydan yakalanan, F1, olaysız kayıtta dk/saat. UCSD'de sözleşme yalnız bu cümledir; kural tarafı boştur.
**C2, tür sonradan eklenirse.** 12 tür sırayla çıkarılır. Bilinmiyor: ne kuralı var ne sözleşmede (modelin o seçeneği silinir). Cümleyle: kuralı yok, sözleşmede var. Kuralla: T1. Ölçü: ortalama olay F1.

- 23.48: C1: 80/99 (F1 0,798; olaysız 6,3 dk/saat), Türkçe 73/99 (0,766; 5,1); UCSD 30/52 ve 25/52, olaysız 0,0. C2 (12 tür): bilinmiyor 0,830, cümleyle 0,836, kuralla 0,843; cümlenin katkısı +0,005 [−0,001; +0,014], gösterilemedi.
