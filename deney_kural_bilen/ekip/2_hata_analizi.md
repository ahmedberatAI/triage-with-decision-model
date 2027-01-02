# Hata çözümlemesi: hazır kurallar (R0) ile karar modeli (S30)

1 Ocak 2027. Yalnız ShanghaiTech, Avenue ve bunların olaysız kayıtları kullanıldı. UCSD, BEHAVE ve CAVIAR'ın puanları etiketleriyle karşılaştırılmadı. (`kod/ON_KAYIT.md` içinde arama yaparken bu kümelerin daha önce yayımlanmış özet satırları ekranda göründü; hesaplarda kullanılmadı.) Model yüklenmedi, ekran kartı kullanılmadı. `kod/` ve `sonuclar/` değişmedi: 2.442 dosyanın adı, boyu ve tarihi öncekiyle aynı.

Betikler ve çıktılar `ekip/hata/` içinde. Her bölümün başında dosya adı yazılı. **Ö** ölçüm, **Y** yorum demektir.

## Kısa sonuç

1. Bilinen sayılar aynen yeniden elde edildi.
2. **Ö:** İki kol gerçekten farklı yanılıyor. Kural 268 olayın 253'ünü, model 216'sını yakalıyor. ShanghaiTech'te yanlış uyarıların yalnız 32 saniyesi ortak (yalnız kural 103 s, yalnız model 59 s).
3. **Ö:** Onay, veto, VEYA, tür güveni ve ardışık ortalama gibi basit düzenler ya hiç ya az kazandırıyor (F1 ortalaması 0,67–0,775). En iyi sonuç, iki puanın da "bu değer olaysız kayıtta ne kadar nadir" ölçüsüne çevrilip toplanmasıyla geldi: **0,863 / 0,741, ortalama 0,802**. Bulut modeli kullanılmıyor, yeni model kararı gerekmiyor. Bu düzen 29 deneme içinden, etiketler görülerek öne çıktı; kanıt değil, adaydır.
4. **Ö:** "Dancing" kuralının yanlış uyarılarının nedeni kişilerin birbirini örtmesi değil. Sınır, kutu genişliğinin tek karelik titremesinin içinde kalıyor.
5. **Ö:** Modelin kaçırdıklarının çoğunda bilgi metinde yoktu. Bilgi metinde olunca model onu kullanıyor.
6. **Y:** Modele yalnız "MET / not met" vermek riskli. Kuralın ne kadar aşıldığı ve bu değerin sahada ne kadar nadir olduğu verilmeli.

## 1. Doğrulama (`1_dogrula.py`)

| Kol | ShanghaiTech F1 | Avenue F1 | Yakalanan (194 / 74) | Olaysız kayıtta dk/saat |
|---|---|---|---|---|
| R0 | 0,832 | 0,462 | 179 / 74 | 16,0 / 54,6 |
| R0A | 0,818 | 0,621 | 155 / 68 | 9,7 / 9,5 |
| S30e | 0,799 | 0,686 | 155 / 61 | 11,1 / 7,9 |
| Ce (bulut) | 0,865 | 0,649 | 178 / 69 | 13,0 / 6,8 |
| SC30e (bulut + model) | 0,842 | 0,737 | 164 / 73 | 11,1 / 7,6 |

Sekiz F1 değeri beklenenle aynı. R0 puanları dökümlerden baştan hesaplandı; kayıtlı puanlarla farkı 0,00000.

**Ölçünün iki sınırı (Ö).** Olayların çoğu kısa parçalar: 1 saniyeden kısa olanlar ShanghaiTech'te 49/194, Avenue'da 34/74. Ayrıca 63 olayın türü etiketsiz (41 + 22). F1 türe bakmaz; yanlış türle verilen uyarı da yakalama sayılır.

## 2. Tamamlayıcılık (`2_tamamlayici.py`)

| | ikisi de | yalnız R0 | yalnız S30 | hiçbiri |
|---|---|---|---|---|
| ShanghaiTech, olay | 145 | 34 | 10 | 5 |
| Avenue, olay | 61 | 13 | 0 | 0 |
| ShanghaiTech, yanlış uyarı (s) | 32 | 103 | 59 | – |
| Avenue, yanlış uyarı (s) | 71 | 271 | 2 | – |

R0A ile S30: ShanghaiTech 136 / 19 / 19 / 20 olay, 18 / 48 / 74 s; Avenue 60 / 8 / 1 / 5 olay, 50 / 60 / 23 s.

Avenue'da R0 neredeyse hep uyarı verdiği için (54,6 dk/saat) 74/74 yakalaması bir başarı değildir.

**Hangi tür kimin? (Ö; yakalanan olay, parantezde doğru türle)**

| Tür | olay | R0 | R0A | S30e | Yorum |
|---|---|---|---|---|---|
| koşma (ST) | 29 | 29 (15) | 21 (15) | 21 (21) | model türü daha doğru söylüyor, R0 daha çok yakalıyor |
| koşma (Ave) | 11 | 11 (6) | 11 (6) | 7 (4) | kural |
| bisiklet (ST) | 57 | 51 (46) | 50 (46) | 49 (45) | birbirini tamamlıyor: 6 yalnız kural, 4 yalnız model |
| motosiklet | 11 | 8 (5) | 7 (5) | 11 (6) | model |
| araba | 21 | 19 (16) | 18 (16) | 20 (20) | model, az farkla |
| kavga | 7 | 7 (0) | 5 (0) | 4 (0) | ikisi de türü bilmiyor |
| bekleme | 3 | 3 (0) | 1 (0) | 0 (0) | ikisi de bilmiyor |
| düşme | 5 | 5 (5) | 5 (5) | 4 (4) | kural |
| zıplama | 5 | 5 (5) | 5 (5) | 5 (3) | kural |
| fırlatma (ST / Ave) | 5 / 15 | 5 (1) / 15 (2) | 3 (1) / 15 (2) | 3 (0) / 15 (0) | türü neredeyse hiç bilinmiyor |
| çok yakın | 7 | 7 (5) | 6 (5) | 4 (4) | kural |
| dans | 3 | 3 (3) | 3 (3) | 3 (0) | R0 hep çaldığı için anlamlı değil |

Düşme, zıplama, dans, bekleme ve fırlatmada olay sayısı 3–7 (Avenue fırlatma hariç). Bu türlerde "kimin türü" yargısı zayıftır.

## 3. Etiketsiz birleşimler (`3_birlesim.py`, `3c_saglamlik.py`, `7_ek.py`)

Eşik hep aynı kuralla bulundu: iki olaysız kaydın ortalaması en çok 10 dk/saat. Etiket yalnız puanlamada kullanıldı. **Denenen bulutsuz düzen: 29.** Ek olarak bir bulut karşılaştırması ve yaklaşık 25 sağlamlık denemesi yapıldı.

| Düzen | F1 ST | F1 Ave | Ortalama | Yakalanan | Testte yanlış dk/saat | Ce'den fark [%95] |
|---|---|---|---|---|---|---|
| Onay: R0 (son 2,6 s) + model | 0,805 | 0,677 | 0,741 | 155 / 62 | 6,8 / 13,3 | −0,016 [−0,090; +0,057] |
| Onay: R0A (son 2,6 s) + model | 0,805 | 0,681 | 0,743 | 150 / 65 | 5,9 / 14,6 | −0,014 [−0,072; +0,045] |
| Model VEYA sıkı kural (2,5 dk/saat) | 0,847 | 0,689 | 0,768 | 170 / 66 | 8,2 / 13,6 | +0,011 [−0,039; +0,075] |
| aynı, 5 dk/saat | 0,845 | 0,668 | 0,756 | 168 / 66 | 8,0 / 15,1 | −0,001 [−0,039; +0,045] |
| aynı, 7,5 dk/saat | 0,852 | 0,632 | 0,742 | 170 / 67 | 7,7 / 16,2 | −0,015 [−0,045; +0,013] |
| Veto, P(yok) ≥ 0,99 ya da 0,95 | 0,828 | 0,620 | 0,724 | 154 / 66 | 4,2 / 16,6 | −0,033 [−0,068; −0,002] |
| Veto, P(yok) ≥ 0,90 | 0,838 | 0,618 | 0,728 | 161 / 66 | 5,0 / 16,6 | −0,029 [−0,066; +0,002] |
| Veto, P(yok) ≥ 0,80 | 0,841 | 0,622 | 0,732 | 161 / 66 | 4,5 / 16,0 | −0,025 [−0,063; +0,006] |
| Tür güveni: güvenilen kural doğrudan, ötekiler model onayıyla | 0,848 | 0,698 | 0,773 | 167 / 66 | 6,7 / 13,5 | +0,016 [−0,046; +0,085] |
| Tür güveni: güvenilen kural VEYA model | 0,846 | 0,704 | 0,775 | 170 / 65 | 8,4 / 12,2 | +0,018 [−0,046; +0,089] |
| Model, 2 / 3 / 4 kararın ortalaması | 0,772 / 0,759 / 0,734 | 0,675 / 0,645 / 0,606 | 0,723 / 0,702 / 0,670 | 151 / 59 (2 karar) | 9,3 / 12,2 (2 karar) | −0,034 (2 karar) |
| R0A + model log-olasılık, katkı ±2'de kırpık | 0,840 | 0,695 | 0,768 | 161 / 67 | 6,1 / 14,4 | +0,011 [−0,039; +0,066] |
| aynı, kırpma ±1 / ±3 / yok | 0,824 / 0,835 / 0,831 | 0,683 / 0,697 / 0,698 | 0,753 / 0,766 / 0,765 | 154–160 / 67 | 5,6–6,4 / 14–15,5 | aralık sıfırı içeriyor |
| R0 + model log-olasılık (kırpma 1–yok) | 0,587–0,607 | 0,644 | 0,615–0,626 | 81–85 / 72 | 0,1 / 19,2 | −0,13 ile −0,14 arası |
| R0, tür başına nadirlik (modelsiz) | 0,844 | 0,660 | 0,752 | 176 / 69 | 10,5 / 14,9 | −0,005 [−0,021; +0,013] |
| Nadirlik: kural ya da model, en nadiri | 0,854 | 0,657 | 0,756 | 178 / 68 | 9,9 / 15,6 | −0,001 [−0,022; +0,023] |
| **Nadirlik toplamı: kural + model** | **0,863** | **0,741** | **0,802** | 175 / 74 | 8,3 / 13,9 | **+0,045 [+0,007; +0,096]** |

Tabloda olmayan 4 düzen: kural yalnız çaldığı karede onay (R0 0,743; R0A 0,720, eşik sıfıra düştüğü için R0A'nın aynısı), R0A + 2 karar ortalaması (0,761), R0A'nın son 1,5 s tepe değeri + model (0,721).

Güvenilen kurallar (olaysız kayıtta tek başına en çok 10 / tür sayısı dk/saat): ShanghaiTech'te araba, bekleme, düşme ve fırlatma dışındakiler; Avenue'da bisiklet, koşma, fırlatma.

**Nadirlik toplamı nasıl hesaplanır?** Her kural puanı için, o türde olaysız kaydın kaçta kaçında en az bu kadar yüksek bir puan görüldüğü bulunur; en küçüğü q_kural'dır. Model için aynı oran 1 − P(yok) ile bulunur: q_model. Puan = −ln(q_kural) − ln(q_model). Bulunan eşik 4,62, yani q_kural × q_model ≈ 0,01. İkisi de olaysız kaydın en yüksek %10'undaysa uyarı verilir; biri çok nadirse öteki zayıf kalabilir.

**Sağlamlık (Ö)**

| Denetim | Ortalama F1 |
|---|---|
| Yanlış uyarı sınırı 5 / 7,5 / 15 dk/saat | 0,794 / 0,800 / 0,783 |
| Eşik yalnız ShanghaiTech'ten / yalnız Avenue'dan | 0,800 / 0,787 |
| Nadirlik olaysız videoların yarısından, eşik öteki yarısından | 0,798 |
| Modelin nadirlik tablosu öteki kümeden | 0,792 |
| R0 yerine R0A | 0,796 |
| Kural yalnız "çaldı / çalmadı" olarak girerse | 0,768 |
| Model zamanda rastgele kaydırılırsa (20 deneme) | 0,690, en yüksek 0,712 |
| Modelsiz, yalnız kural nadirliği | 0,752 |
| Aynı yöntem bulut kuralıyla (C + model) | 0,799 |
| Bir tür çıkarılınca (9 deneme) | 0,770–0,804 |

Farklar: S30e'den +0,060 [+0,020; +0,114], R0A'dan +0,083 [+0,050; +0,126], SC30e'den +0,013 [−0,006; +0,034]. Ce'ye karşı kazanç bütünüyle Avenue'dan geliyor (+0,093 [+0,021; +0,193]); ShanghaiTech'te fark yok (−0,002 [−0,027; +0,020]).

**Okuma**
- **Ö:** Modelin katkısı gerçek. Zamanlaması bozulunca sonuç kuralın tek başına verdiğinin altına düşüyor.
- **Ö:** Kuralın sınıra ne kadar yaklaştığı bilgisi önemli. Yalnız "çaldı / çalmadı" kalınca 0,034 kaybediliyor.
- **Ö:** Aynı yöntemde bulut kuralının hazır kurala üstünlüğü kalmıyor (0,799 ve 0,802; fark +0,003 [−0,009; +0,015]).

**Aşırı uyum uyarısı**
- 29 denemeden en iyisi seçildi. Nadirlik toplamını, kuralın tek başına nadirlik sonucunu gördükten sonra ekledim. +0,045 değeri bu yüzden iyimserdir; aralık çoklu deneme için düzeltilmedi.
- Lehine olan: düzen iki kümenin her birinde ayrı ayrı 29 denemenin birincisi (yalnız ShanghaiTech'e bakıp seçilse Avenue'da 0,741, tersi 0,863). Yine de iki küme de proje boyunca görüldü; bu bağımsız bir kanıt değildir.
- Öteki düzenlerin 0,74–0,775 arasındaki sıralaması gürültü düzeyindedir; aralarında seçim yapılmamalı.
- Sahanın olaysız kaydını ister. `ON_KAYIT.md`'ye göre BEHAVE'in olaysız kaydı yok, CAVIAR'ınki başka kameralardan. Bu kümelerde ne yapılacağı puan görülmeden yazılmalı.
- R0A ve nadirlik sahaya göre ayarlanır, Ce ayarlanmaz. C'ye aynı ayar tek başına uygulanınca 0,730'a düşüyor, yani Ce'nin aleyhine bir haksızlık görünmüyor.

**Üst sınırlar: etiketle seçilir, KULLANILAMAZ (`3b_ust_sinir.py`)**

| | ST | Ave | Ortalama |
|---|---|---|---|
| Tür başına en iyi kaynak (yok / R0 / R0A / S30) | 0,866 | 0,712 | 0,789 |
| R0 ile S30 arasında kusursuz hakem | 0,958 | 0,805 | 0,881 |
| S30, etiketle en iyi eşik | 0,815 | 0,686 | 0,751 |

ShanghaiTech'teki tür seçimi yerel aramayla bulundu; gerçek en iyi değer biraz yüksek olabilir. Nadirlik toplamı tür seçiminin üst sınırını ortalamada geçiyor (0,802 ve 0,789); ShanghaiTech'te biraz altında. Bunu puanların büyüklüğünü de kullandığı için yapabiliyor (Y).

## 4. R0'ın yanlış uyarıları (`4_kural_yanlis.py`, `4b_ek.py`, `6_duzeltme.py`)

AUC 0,5 ayırmıyor, 1 ya da 0 tam ayırıyor demektir. Bölüm = kuralın aralıksız çaldığı süre.

**Dans (Avenue; testte 337 s, olaysızda 54,5 dk/saat).**
- **Ö: Neden örtülme değil.** Kuralı tetikleyen kişinin önünde birinin bulunma payı olaysızda %50, sıradan kişide %46. Kenarda olma payı %25 ve %22.
- **Ö:** Ölçü, son 1 saniyedeki en büyük tek karelik boy/en değişimi. Sınır 1,5/s, 25 kare/s'de tek karede %6 değişim demek. Sıradan bir kişinin ortancası zaten 1,49; kişilerin %50'si sınırı aşıyor.
- **Ö:** Ölçü kişilerin en yükseğini aldığı için kalabalıkla büyüyor: 1 kişide sürenin %5'i, 2–3 kişide %57'si, 4–6 kişide %91'i, 7 ve üstünde %98'i.
- **Ö:** Gerçek dans yalnız 2 bölümde. Herhangi bir olayı yanlıştan en iyi ayıran ölçümler: en yüksek hız AUC 0,83, toplam hareket 0,79, ivme 0,78. Ortanca değişim hızı 0,69; yeterli değil.
- **Ö:** Nadirlik düzeninden dans kuralı tümüyle çıkarılınca F1 değişmiyor.

**Düşme (ShanghaiTech; testte 96 s, olaysızda 9,3 dk/saat).**
- **Ö: Asıl neden görüntü kenarı.** Yanlış uyarı süresinin %63–67'sinde kişi kenarda; sıradan kişide bu %24. Örtülme payı %28–32, sıradan kişide %26.
- **Ö:** Sıradan bir kişinin sınırı aşma olasılığı kenarda %21, örtülüyken %4, ikisi de değilken %2.
- **Ö: Ölçünün adı yanıltıcı.** Özetteki `sudden_height_drop_pct` boy kaybını değil, boy/en oranındaki düşüşü ölçüyor. Yanlış bölümlerde boy en çok %22–27 kısalıyor, genişlik iki katına çıkıyor. Gerçek düşmede boy %48 kısalıyor. Okuma kılavuzu ve ilk taslaktaki kural metni de ("loses 45% of their height") aynı hatayı taşıyor.
- **Ö:** Gerçek düşme (9 bölüm, 4 video) ile yanlışı ayıran: düşüş miktarı AUC 0,80 (ortanca 0,67 ve 0,51), boy kısalması 0,68, kenarda olmama 0,69.

**Araba (ShanghaiTech; olaysızda 3,6 dk/saat).**
- **Ö: Tek neden park etmiş bir araba.** Olaysızdaki 10.624 araba kutusunun 10.609'u kamera 02'nin sağ üst köşesinde. Bu kamera olaysız yanlış uyarının R0'da 249/986, S30'da 248/685 saniyesini veriyor; iki kol da aynı yerde yanılıyor.
- **Ö:** Ayıran ölçü izlerde var ama 33 ölçümde yok: arabanın son 2 saniyedeki yer değiştirmesi, AUC 0,998. Kutu boyu 0,999, güven 0,952. Olay yalnız 6 videodan, yanlışların hepsi tek arabadan; genelleme sınanmadı.
- **Ö:** Duran arabayı susturmak geliştirme F1'ini yükseltmiyor (S30 0,741; nadirlik toplamı 0,795). Yararı olaysız kayıtta; eşik de bu yüzden gevşiyor.

**Çok yakın (Avenue).**
- **Ö:** Yanlış bölümlerin çoğu görüntünün sol ya da sağ kenarında kesilmiş ince kutular: eni görüntünün %3–4'ü, boy/en yaklaşık 10. Gerçek yakın kişide boy/en 2,8.
- **Ö:** Ayıran: güven AUC 0,96 (0,85 ve 0,3), boy/en 0,90, boy 0,95. Doğru türden yalnız 4 bölüm var.

**Bekleme, zıplama, fırlatma (ShanghaiTech).**
- Bekleme: doğru türle yakalanan olay yok, ayırma ölçülemiyor.
- Zıplama: yanlışlar kalabalıkta. En yakın çift uzaklığı AUC 0,94 (1,19 ve 0,31 boy), yakın çift sayısı 0,10. 15 bölüm 5 videodan.
- Fırlatma: olaysızda 323 bölüm, ortalama 0,2 s. En büyük kişi yanlışlarda daha büyük (AUC 0,22).

## 5. S30'un kaçırdıkları ve yanlış uyarıları (`5_model.py`, `6_duzeltme.py`)

**Kaçırılan 52 olay: bilgi metinde var mıydı? (Ö)** "Var", olayın türündeki hazır sınırın özetteki sayıyla aşılmasıdır.

| | ST (39) | Ave (13) | Toplam |
|---|---|---|---|
| Zamanında karar yok (kısa olay, 1,5 s aralık, 1,1 s gecikme) | 9 | 2 | 11 |
| Kanıt hiçbir karede yok (algılayıcı ya da ölçüm kaçırdı) | 19 | 1 | 20 |
| Karelerde var, özet metninde yok | 3 | 2 | 5 |
| Metinde sınırın %70'i var, model uyarmadı | 2 | 8 | 10 |
| Metinde sınır aşılmış, model uyarmadı | 6 | 0 | 6 |

- En az 36'sında (%69) model bilgiyi almadı. Açık model yanılgısı en çok 6; bunların 3'ünün türü etiketsiz.
- Avenue'daki 13 kaçırmanın 10'u tek videoda (01), çoğu 0,1–0,3 saniyelik "çok yakın" parçaları. Metinde en büyük kişi %39–43; bu bir model yanılgısından çok etiket parçalanması gibi duruyor (Y).
- Bilgi metinde olunca 1 − P(yok) ortalaması: bisiklet 0,99 (43 olay), motosiklet 1,00 (6), araba 0,99 (15), koşma 0,99 (8). Zayıf olanlar: düşme 0,72 (5), bekleme 0,60 (1), fırlatma 0,52 (1).

**Yanlış uyarılar, olaysız kayıt (Ö)**

| Tür | karar | kendi kuralı son 1,5 s'de aşılmamış | Metinde ne vardı |
|---|---|---|---|
| araba (ST) | 178 | 7 | park etmiş araba, güven ortancası 0,61 |
| koşma (ST) | 142 | 87 | hız ortancası 2,7 m/s; %10'unda 5,5'in üstü (iz sıçraması) |
| düşme (ST) | 64 | 23 | boy/en düşüşü ortancası %44 |
| bekleme (ST) | 49 | 31 | ortanca 10 s |
| zıplama (ST) | 35 | **35** | sıçrama ortancası 0,06 m: **kanıt yok, doğrudan yanılgı** |
| bisiklet (ST) | 13 | 9 | kısa görülmüş; örneklerde sürenin %12'si |
| kaykay (ST) | 8 | 4 | |
| çok yakın (Ave) | 45 | 24 | en büyük kişi ortancası %53 |
| dans (Ave) | 6 | 0 | kural zaten hep aşılı |
| koşma (Ave) | 4 | 4 | |
| **Toplam** | ST 490, Ave 56 | ST 196 (%40), Ave 29 (%52) | ST'de fırlatma 1, Ave'de bisiklet 1 dâhil |

**Seçenek yanlılığı var mı? Evet, iki kümede de (Ö).** Olaysız kayıtta ortalama olasılık:

| ShanghaiTech (2.267 karar) | hepsi | sakin 450 karar | Avenue (394 karar) | hepsi |
|---|---|---|---|---|
| uyarı yok | 0,599 | 0,849 | uyarı yok | 0,581 |
| zıplama | **0,125** | **0,070** | çok yakın | **0,208** |
| düşme | 0,083 | 0,034 | dans | **0,182** |
| araba | 0,072 | 0,001 | koşma | 0,024 |
| koşma | 0,060 | 0,015 | bisiklet | 0,003 |
| bekleme | 0,030 | 0,023 | fırlatma | 0,003 |
| kaykay | 0,013 | 0,002 | | |
| fırlatma | 0,007 | 0,003 | | |
| bisiklet | 0,006 | 0,001 | | |
| kavga, motosiklet, el arabası | ≤ 0,002 | ≤ 0,001 | | |

"Sakin", dans dışında hiçbir kuralın sınırının %60'ına gelmediği karardır; Avenue'da yalnız 8 tane var, kullanılmadı.
- Zıplama sakin sahnede bile en olası uyarı seçeneği. Kavga ve fırlatma ise neredeyse hiç seçilmiyor; kavga olaylarında kavga olasılığı 0,01.
- Yanlılık seçeneğin sırasından gelmiyor: sıra ters çevrilince kararların %97,8'i (ST) ve %94,6'sı (Ave) aynı. Bu, modelin önceki istem düzeninde (S0) ölçüldü; S30 düzeninde ölçülmedi.

## 6. Kural sonucunu modele vermek neyi düzeltir?

Modele kural sonucu verilmedi; aşağıdakiler üst ve alt sınır hesaplarıdır. **"Düzelir" yargıları yorumdur.**

| Hata | Büyüklük (Ö) | Düzelir mi? (Y) |
|---|---|---|
| Kanıtsız zıplama | 35 karar, hepsinde kural aşılmamış | Büyük olasılıkla |
| Kısa görülen bisiklet, kaykay | 13 / 21 karar | Büyük olasılıkla; kuralın süre şartı yardımcı |
| 2–3 m/s'yi koşma sayma | 87 / 142 karar | Kısmen, ama gerçek koşuyu da susturabilir (aşağıda) |
| Park etmiş araba | 178 kararın 171'inde kural da aşılı | **Hayır; "MET" yanlış uyarıyı güçlendirir.** Yer değiştirme ölçüsü gerekir |
| Düşme (çoğu kenardaki kişi) | 41 / 64 kararda kural da aşılı | Hayır; önce ölçüm düzeltilmeli |
| Dans | Avenue'da kararların %98'inde kural aşılı | Hayır; kural bilgi taşımıyor |
| Algılanmayan ya da geç kalan olay | 52 kaçırmanın 31'i | Hayır |
| Karelerde olup metinde olmayan kanıt | 5 kaçırma | Evet; son 1,5 s'nin tepe değeri verilirse |
| Kavga, fırlatma, bekleme türü | doğru türle 0 olay | Zor; hazır kural da türü bulamıyor |

**İki uçtaki davranış (Ö)**

| | ST F1 | Ave F1 |
|---|---|---|
| S30, olduğu gibi | 0,799 | 0,686 |
| Model "not met"e tam uyarsa (kendi türünün kuralı şart) | 0,757 | 0,575 |
| Model her "MET"e inanırsa | 0,800 | 0,452 |

Modelin doğru uyarılarının da %27'sinde (ST) ve %29'unda (Ave) kendi türünün kuralı aşılmamış. Kural sonucu yanlış uyarıyı azaltırken bunları da tehlikeye atar.

**İlk taslaktaki istem için somut uyarılar**
1. Olaysız kararların ShanghaiTech'te %49'unda, Avenue'da %98'inde en az bir kural "MET". Bu işaret tek başına ayırt etmiyor.
2. Hazır koşma sınırı 3,4 m/s. 29 koşma olayının yalnız 8'i metinde bu hıza ulaşıyor; ortanca 2,7 m/s. Sınırı istemde yazmak modeli gerçek koşularda susturabilir. Olaysız kayıtta hızın %95'i 2,3 m/s'nin altında.
3. Düşme cümlesi "boy kaybı" diyor, ölçü boy/en. Cümle ya da ölçü düzeltilmeli.
4. "MET" yerine kuralın sahadaki nadirliği yazılabilir (ör. "bu sahadaki olaysız sürenin %2'sinde görülür"). Gerekçe: kural ikili olunca F1 0,802'den 0,768'e düşüyor. Modelin bu cümleyi doğru kullanacağı **ölçülmedi**.

## Öneri (Y)

1. Nadirlik toplamı ekran kartı gerektirmeyen taban olarak kayda yazılsın; tanım ve eşik değerlendirmeden önce dondurulsun. Kuralları bilen model (KS1), S30 ve R0A'nın yanında bunu da geçmeli. Geçemezse kuralları isteme koymanın ek yararı gösterilmemiş olur.
2. KS1'in kendi puanı da aynı yolla kural nadirliğiyle toplanıp ayrıca verilsin.
3. Ölçüm düzeltmeleri (kenardaki kişiyi düşme ve çok yakın ölçüsünden çıkarma, arabanın yer değiştirmesi, son 1,5 s'nin tepe değeri) ayrı kol olarak sınansın. Bunlar bu iki kümeye bakılarak düşünüldü; başka kümede doğrulanmadan kazanç sayılmamalı.

## Yapılmayanlar

- Model yeni istemle çalıştırılmadı; Bölüm 6'daki etkiler kestirimdir.
- Üç ayrılmış kümede hiçbir düzen puanlanmadı.
- Videolara gözle bakılmadı. Nedenler kutu ve iz ölçülerinden çıkarıldı.
