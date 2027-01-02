> Herkese açık kopya. Yerel yollar, cihaz adı ve proje sahibini anan ifadeler sadeleştirildi; saatler, tanımlar, sayılar ve kararlar özgün kayıtla aynıdır. Bu yüzden yol içeren birkaç dosyanın SHA-256 özeti buradaki kopyayla tutmaz.

# T1 doğrulaması: IITB-Corridor

## 2 Ocak 2027, 00.06: kural (hiçbir dosya indirilmeden ve açılmadan)

Proje sahibi indirmeyi ve bütün adımları onayladı.

**Neden bu küme.** Görüntüsüne de etiketine de projede bakılmadı. Yayımlanmış özetlerden bilinenler: tek sabit kamera, 1920x1080, canlandırma olaylar, test karelerinin yaklaşık %60'ı olaylı, on olay türü.

**Dondurulan yöntem (T1).** `nadirlik.py T1`: hazır kurallar + eğitimsiz karar modeli (S30 istemi), iki geliştirme sahasının olaysız kaydından çıkarılmış tablolar, eşik 4,435. Hiçbir sayı bu kümeye göre değiştirilmez.

**Sözleşme.** Yalnız tür adlarından ve sahne tanımından yazılır; görüntüye bakılmaz. Ölçümlerle ifade edilebilen türler girer: bisiklet, koşma ve kovalama, uzun süre bekleme, kavga, topla oynama, sahipsiz çanta. Yüz gizleme, şüpheli nesne taşıma ve protesto ölçümlerle ifade edilemez; sözleşmeye konmaz, olayları bütün yöntemler için kaçırılmış sayılır. Ayrıca yalnız kapsanan türlerin sonucu verilir.

**Kollar.** R0 hazır kurallar; R0A eğitim kaydıyla sıkılmış hazır kurallar (hedef sahanın olaysız kaydını kullanır, rakibin lehine); S30e karar modeli (0,60); T0 modelsiz nadirlik (3,007); **T1**; Ce bulutun yazdığı kurallar (0,39; eski yöntemle, araçsız ve geri bildirimsiz ayrı bir oturumda yazılır); HEP hiç susmayan taban.

**Ölçüt.** Bileşik olay F1, bir dakikalık bölümlerle %95 aralık (2000 örnek). Yanında: yakalama, eğitim kaydında yanlış uyarı (dk/saat), kare AUC'si. HEP tabanının burada yüksek olması bekleniyor (yaklaşık 0,75), bu yüzden F1 tek başına okunmaz.

**Yorum kuralı.**
1. Birincil: T1 − R0A. Aralık bütünüyle sıfırın üstündeyse "T1 ayarlanan kurallardan üstün"; sıfırı içeriyorsa "gösterilemedi"; altındaysa "geride".
2. T1 − T0: karar modelinin payı. Aynı okuma.
3. T1 − Ce: aralığın alt ucu −0,02'nin üstündeyse bulutun yerini tutuyor; değilse "gösterilemedi".
4. T1 ana tasarım önerisi olur: 1. maddede üstünlük **ve** kartta uçtan uca çalışma sağlanırsa. Aksi hâlde mevcut tasarım önerilir.
Puanlama bir kez yapılır. Sonuç ne olursa olsun yazılır; kollar ve eşikler sonradan değiştirilmez.

**Açma kuralı.** Zip içeriği önce yalnız uzantı ve boyut olarak listelenir; adlar etiket ele verebileceği için ekrana yazılmaz, videolar karışık numaralarla yeniden adlandırılır. Etiket dosyaları ayrı klasöre, açılmadan konur.

```
89e48ee6c7b555b839f16a8c2de7940943755108aa4de06bdc36f4bf874a68f4  nadirlik.py
970850279c0dcf73708e0c4c8eccdcb411af66f4cb13772939f52cea0f47bea6  kural_bilen_pc_kos.py
96bea29ad9821effc91e27a861ded7dea1deed557e027f5aa239a66523b2028c  ../kod/rules.py
b6cadc31b88cbee334ce7189264d9b280005d4b40b3a0c2fef7d01012ec3ffbc  ../kod/karar.py
432850dcd68ca5a723effd0dd0c6b956214f11dff63707209d5dbc846de5b5c7  ../kod/s1_kos.py
02cbb5e11ea9678fc8ae25e29246773be57411930a6e11e317acf734856ee0b0  ../kod/temiz_test.py
298e802cbcf9f6d47be4142a4f890fedeab3efaafb03265880bdecd772226337  ../kod/ozet.py
b2f6693d4cf737fb438e0bfc457fed1141df6283425196af70207edd21a63715  ../kod/features.py
83fcbf4c23aaa323def9fffd22454b2a145bd4e33a42ef235c2f1f4f0aa0d940  ../kod/ds_dump.py
a1624d1d876ecfdcac56afbe1ed3bedb1f836d828aefc0937aa13113825423c8  ../kod/sozlesme/okuma_kilavuzu.txt
966de4ea7daaf935fe47979ef7769b4f3c15a10c9a817bdfe05f3450cbf2fb76  ../kod/kurallar/son_esikler.json
```

- Not (00.08): eşik `nadirlik.py` betiğinin 0,01 adımlı ızgarasında 4,44 çıkar; yukarıdaki 4,435 aynı eşiğin ince ızgaradaki değeridir. Doğrulamada betik olduğu gibi kullanılır: 4,44. Kart sürümü (kart/canli_t1.py) 31 videoda cevrimdışı T1 ile aynı kararı verdi.

- 00.39: test arşivi indi: 150 video, 1920x1080, 25 kare/s, 181.717 kare (121 dk). Videolar karışık numarayla çıkarıldı; 150 etiket dosyası ve ad eşlemesi `kapali_test/` içinde, açılmadı. Bulutun kuralları (c_iitb.json) araçsız, tek denemede yazıldı ve donduruldu.
f294de73ae0a65f8152952a9a5c1dae117dc532d2c1478970b61860dd9e47e31 *c_iitb.json
cd2e4b2d2cdc924c49c8d0d6830e995e9aa8f6533dc4613d7c41e96102c55793 *iitb.json

- 00.51: puanlama betikleri etiketler kapalıyken yazıldı:
100ee54293c80622b8ea7b2efa25eb70e78ab4d433d5cade8a0f4d7f1ebdd8f5 *kollar.py
335e84840de93079fde0de706dbf55744930f98b7f0ded5ac909040814364d10 *kollar.sh
1759140a69bf503aae4986189de26020e4e450437516afec9b79cb769c590a57 *puan.py

- 02.45: bütün kararlar hazır, etiketler açılmadan özetleri:
d5e10f1f96a2d814d6a67db05b107ea7ce80768b51e533ad1502197825251468  pc/iitb_T0.npz
4150ad636da287ef55407e585c4934acfbae998c569e411694f788753b2c921f  pc/iitb_T1.npz
16c182b94cf017d59055a6c64cf15e0ca3f4c12133649ef69689dd5205b6f6f0  pc/iitb_S30e.npz
b8e3c0c12d6d223f4d5ce33e45e1ed2abd208a71082e39d08a720edf091c37df  pc/iitb_Ce.npz
e4ebe03424e8f28d1f8fe1b51d46b0e8bfe5fbb274148cfeea1543bdc78b64c0  pc/iitb_R0A.npz
e4ebe03424e8f28d1f8fe1b51d46b0e8bfe5fbb274148cfeea1543bdc78b64c0  etiketsiz/iitb_R0.npz
0106bfb7f60e94fa2810f4239d0b969a2a110ecacbef358b189b0fd72ddcb533  pc/iitb_normal_T1.npz
080553f89f997fe37be8fb5415018ef6f77e244ec55e28fd97eb81d25be88ef4  pc/iitb_normal_R0A.npz

- 02.45: etiketler açıldı ve puanlama bir kez çalıştırıldı (sonuc.json).

### Sonuç (bir kez)
T1 0,826 [0,778; 0,868], R0A = R0 0,769 [0,713; 0,818] (eğitim kaydında zaten 10 dk/saatin altında olduğu için sıkılmadı), T0 0,834, S30e 0,786, Ce 0,832, hiç susmayan 0,762.
1. T1 − R0A +0,057 [+0,030; +0,088]: **T1 ayarlanan kurallardan üstün.**
2. T1 − T0 −0,008 [−0,019; +0,002]: **karar modelinin katkısı gösterilemedi.**
3. T1 − Ce −0,006 [−0,026; +0,014]: alt uç −0,02'nin az altında; yerini tuttuğu **gösterilemedi**.

Aşağıdaki çözümlemeler etiketler açıldıktan sonra eklendi.
- Etiketler yalnız 0/1; olay türü verilmemiş. Planlanan "yalnız kapsanan türler" dökümü bu yüzden **yapılamadı**. Kaçırılan olayların türü bilinmiyor.
- Bağımsız hesap bütün F1 ve yakalama sayılarını yeniden verdi.
- **Eşit yanlış uyarıda** (eşik hedef sahanın eğitim kaydından; sonradan): 10 dk/saatte T0 0,840, Ce 0,832, R0 0,821, T1 0,799; 5 dk/saatte T0 0,760, T1 0,683, R0 0,671, Ce 0,660. Yani T1'in taşınan eşikle R0'a üstünlüğü büyük ölçüde daha gevşek çalışma noktasından geliyor; T0'ınki dar sınırda da sürüyor.
- Eşit yanlış uyarıda farklar (sonradan, ek2.json): 10 dk/saat T0 − R0 +0,018 [+0,007; +0,032], T1 − R0 −0,022 [−0,041; −0,005], T0 − T1 +0,040 [+0,023; +0,062]; 5 dk/saat T0 − R0 +0,089 [+0,056; +0,130], T0 − Ce +0,100 [+0,061; +0,147], T0 − T1 +0,077 [+0,051; +0,109].

### Mimari kararı
Önceden yazılan 1. koşul sağlandı, 2. maddede karar modelinin katkısı gösterilemedi. Bu iki sonuç birlikte **iki kipli düzeni** gösteriyor; yeni bir puanlama ya da eşik eklenmez:
- **Uyku kipi (T0):** sözleşmedeki bütün türlerin hazır kuralı varsa yalnız kural nadirliği çalışır (eşik 3,007). Model bellekte bekler, GPU'yu kullanmaz.
- **Uyanık kip (T1):** kuralı olmayan bir tür varsa ya da cümleyle eklenirse karar modeli uyanır, puan nadirlik toplamıdır (eşik 4,44).
İki kip de bu kümede önceden yazılmış kol olarak bir kez puanlandı. İkisi arasında geçişi yapan bütün, tek parça olarak ayrı bir kümede sınanmadı.

## 2 Ocak 2027, 02.55: denetim sonrası düzeltmeler ve M düzeninin tanımı

Bağımsız denetim (denetci/denetim.md) bütün F1 değerlerini yeniden üretti. Yukarıdaki yorumlar şöyle düzeltilir:
- T1'in R0'a üstünlüğünün **tamamı** daha gevşek çalışma noktasından geliyor. Eşit yanlış uyarıda (10 dk/saat) T1, R0'dan geride.
- Karar modeli bilinen türlerde bu kümede katkı vermiyor; eşit yanlış uyarıda **zarar veriyor** (T1 − T0: −0,040 ve −0,077).
- T0, hazır kuralların tür başına sınırları olaysız kayıtla yeniden ayarlanmış hâlidir (en belirgini oyalanma: 10 s yerine yaklaşık 5,8 s). R0'a üstünlüğü 10 dk/saat ve altında gerçek; kendi çalışma noktasında (12,8 dk/saat) fark yok.
- T0 ve T1 bu kameranın olaysız kaydında 10 dk/saati aşıyor (12,8 ve 12,3). R0A yalnız sıkılabildiği için burada R0'ın aynısı kaldı.
- R0, hiç susmayan tabandan ayırt edilemiyor (+0,007 [−0,037; +0,049]). Tek kamera, canlandırma olaylar.

**M düzeni (bulutsuz iş bölümü); puanı hesaplanmadan önce tanımlandı.** Uyarı = T0 uyarısı YA DA (karar modelinin en olası seçeneği **kuralı olmayan** bir tür ve 1 − P(uyarı yok) ≥ 0,60). İki puan birleştirilmez. 0,60, 24 Aralık'ta dondurulan eşiktir. Kuralı olmayan tür yoksa model çalışmaz. Yeni sayı ya da eşik seçilmez. Etiketler açık olduğu için bu hesap keşif niteliğindedir; amaç, bilinen türlerde T0'dan geriye düşülmediğini ve eklenen türün yakalandığını görmektir.

**M düzeninin sonucu (m_duzeni.json, m_iitb.json).** Bilinen türlerde T0 ile aynı (beş kümede fark 0). IITB'de kuralı olmayan sahipsiz çanta için model çalışınca 150 yerine 151 olay, F1 farkı −0,003 [−0,009; +0,003], olaysız kayıtta 12,8 yerine 14,8 dk/saat. Tekerlekli beş türün kuralı çıkarılıp tek cümle konunca 99 olayın 80'i (Türkçe 79); bütün olaylarda F1 0,819'dan 0,833'e, fark +0,014 [−0,012; +0,050], gösterilemedi; kurallar baştan olsaydı 0,842.
**Son mimari M'dir.** T1 (puanları toplayan düzen) ana tasarım yapılmadı.

## 2 Ocak 2027, 05.27: son mimari (M) kartta

- **Model uykuda** (Avenue, 9 video): kareden kurala 34 / 43 ms, GPU %36, model çağrısı 0, 39/39 olay.
- **Çalışırken Türkçe cümle ekleme** (9 video): 8 değişiklik, hazır olma 1,7 s, ilk karar 3,4 s, kayıp kare 0.
- **Uzun koşu** (IITB eğitim videoları, 70 video art arda, 1080p, model açık): aynı dosya iki kez oynatıldı. Isınma geçişi 61,9 dk, 2.170 karar; asıl koşu 61,9 dk, 2.177 karar. İkisinde de kayıp kare 0, hata 0, 2 saniyeyi aşan karar 0; kareden modelin kararına 938 / 998 ms; en yüksek 72 °C. Toplam 124 dakika; kart düşmedi, yeniden başlamadı.
- **Çevrimdışı hesapla karşılaştırma** (kart/uzun_karsilastir.py): uyarıda geçen süre canlı 16,3, çevrimdışı 16,3 dk/saat (yalnız kurallar 14,2); karelerin %97,5'inde karar aynı.
- Kayıtlardaki "kip: t1" yalnız sabit bir etikettir; çalışan düzen M'dir (uyku koşusunda 0 model çağrısı, uzun koşuda çevrimdışı M ile aynı süre).

## 2 Ocak 2027, öğle: dış eleştiri üzerine eklenenler (etiketler açıkken, hepsi sonradan)

- **Hiç susmayan tabana fark (ek3.json).** 5 dk/saatte T0 −0,002 [−0,048; +0,046]: taban geçilmiyor; öteki kollar tabanın altında. 10 dk/saatte T0 +0,077 [+0,047; +0,111]. Testin olaysız bölümlerinde T0 16,1 dk/saat (5 sınırında), taban 60.
- **Küçük ağ (Msde) IITB-Corridor'da (kucuk_ag.py, kucuk_ag.json).** 24 Aralık tarifiyle eğitildi (havuz ayarli2/havuz_a.jsonl, eşik 0,50); denetim: yeniden eğitilen UCSD ağı kayıtlı ağla aynı, fark 0. Taşınan eşikle 0,814, 148 olay, olaysız 17,3 dk/saat, AUC 64,0. Eşit yanlış uyarıda 0,801 (10) ve 0,657 (5); T0 farkı +0,038 [+0,017; +0,062] ve +0,103 [+0,068; +0,146].
- **Eğri (sonuclar/pc/t1_sekil.json).** 5-10 dk/saat arasında hiçbir kol T0'dan çok olay yakalamıyor. 4,5'in altında T0 basamaklı puan yüzünden 67 olaya düşüyor; 4 dk/saatte T1 90.
- Sözcük girişi/çıkışı tabloları GGUF başlığında Q8_0: T1 raporundaki 8 bit doğru, ana rapordaki 4 bit yanlıştı, düzeltildi.
