# IITB-Corridor doğrulamasının bağımsız denetimi (2 Ocak 2027)

Kod: `d1.py` (dökümlerden kural puanları), `d2.py` ve `d3.py` (tablolar, kollar, puanlama). Tam çıktı: `cikti.txt`, `denetim.json`. Projeden yalnız döküm yükleyicisi, `features.py` ve `rules.py` kullanıldı. Ce ve S30e için kayıtlı puanlar alındı, bu iki kol baştan kurulmadı. Model çalıştırılmadı; kayıtlı logitler kullanıldı.

## 1. Yeniden hesap: sayılar doğru

Kayıtlı kararlarla farklı kare sayısı (test, 181.717 kare): R0 0, T0 0, T1 2 (logitlerin yuvarlanmasından).

| Kol | Benim F1 [%95] | Rapor F1 [%95] | Yakalanan (ikisi de) | Olaysız iitb, dk/saat |
|---|---|---|---|---|
| R0 | 0,769 [0,715; 0,816] | 0,769 [0,713; 0,818] | 122/153 | 8,1 |
| T0 | 0,834 [0,786; 0,875] | 0,834 [0,786; 0,874] | 150/153 | 12,8 |
| T1 | 0,826 [0,778; 0,868] | 0,826 [0,778; 0,868] | 147/153 | 12,3 |
| Ce | 0,832 [0,776; 0,878] | 0,832 [0,777; 0,878] | 147/153 | 9,7 |
| Hiç susmayan | 0,762 [0,718; 0,803] | 0,762 [0,717; 0,803] | 153/153 | – |

| Fark | Benim | Rapor | Yeniden örnekleme birimi video olursa |
|---|---|---|---|
| T1 − R0 | +0,057 [+0,031; +0,087] | +0,057 [+0,030; +0,088] | [+0,030; +0,087] |
| T1 − T0 | −0,008 [−0,019; +0,002] | −0,008 [−0,019; +0,002] | [−0,019; +0,002] |
| T0 − R0 | +0,065 [+0,037; +0,097] | +0,065 [+0,037; +0,097] | [+0,037; +0,097] |
| T1 − Ce | −0,006 [−0,025; +0,014] | −0,006 [−0,026; +0,014] | [−0,031; +0,020] |

## 2. Eşit yanlış uyarı

Eşik, olaysız iitb kaydında verilen süreyi aşmayan en düşük değerdir.

| dk/saat | R0 | T0 | T1 | Ce | T0 − R0 | T1 − R0 | T1 − T0 |
|---|---|---|---|---|---|---|---|
| 12,8 (T0'ın kendi noktası) | 0,833 | 0,834 | 0,832 | 0,840 | +0,001 [0,000; +0,001] | −0,002 [−0,009; +0,006] | −0,002 [−0,009; +0,005] |
| 12,3 (T1'in kendi noktası) | 0,832 | 0,836 | 0,826 | 0,840 | +0,003 [0,000; +0,009] | −0,007 [−0,019; +0,005] | −0,010 [−0,021; 0,000] |
| 10 | 0,821 | 0,840 | 0,799 | 0,832 | +0,018 [+0,006; +0,033] | −0,022 [−0,041; −0,005] | −0,040 [−0,061; −0,022] |
| 8,1 (R0'ın kendi noktası) | 0,769 | 0,839 | 0,777 | 0,833 | +0,070 [+0,045; +0,100] | +0,007 [−0,017; +0,033] | −0,063 [−0,091; −0,039] |
| 5 | 0,671 | 0,760 | 0,683 | 0,660 | +0,089 [+0,055; +0,128] | +0,011 [−0,023; +0,050] | −0,077 [−0,107; −0,050] |

10 ve 5 satırları rapordaki sayılarla aynıdır (KAYIT.md, ek2.json). 12,8, 12,3 ve 8,1 satırları yenidir; KAYIT.md'de yoktur. Hepsi etiketler açıldıktan sonra yapılmış çözümlemelerdir ve eşik hedef sahanın kaydını kullanır.

## 3. Sızıntı ve adillik

- **iitb'den gelen sayı yok.** q tabloları iki geliştirme sahasının dökümlerinden yeniden kuruldu ve aynı kararları verdi. Bu sahaların kayıtlı puan dosyaları 23–24 Aralık tarihli. Kendi hesabım aynı eşikleri veriyor (T0 3,006; T1 4,434).
- **Özetler.** KAYIT.md'deki bütün SHA-256 değerleri tutuyor: 11 dosyalık ilk liste, iki sözleşme ve kural dosyası, üç betik, sekiz puan dosyası. Özeti alınmamış ama sonucu etkileyen dosyalar var: `common.py`, `s0_kos.py`, `kurallar_c.py`, `etiketsiz_deger.py`, `yanlis_uyari.py`, `ozet2.py`, `kare_auc.py`, `esik_etiketsiz.py`. Ana kod klasöründe 1 Ocak 22.00'den sonra değişmiş dosya yok. `~/proje_iitb/kod` yalnız `iitb` girdisi ile iki yeni dosyada farklı.
- **Algılayıcı ayarı.** iitb dökümleri karttaki `kod_t1/configs/pgie_yolo11s.txt` ile, geliştirme dökümleri `kod/configs/...` ile alınmış. Kartta olduğu için iki dosyanın aynı olduğunu denetleyemedim. KAYIT.md'de geçmiyor.
- **Etiketler bir kez, dondurmadan sonra.** Kanıtlar uyumlu: puanlama betikleri 00.44 ve 00.51, son puan dosyası 02.45.33, etiket dosyalarının ilk okunması 02.45.41, `sonuc.json` 02.45.46. Disk `relatime` ile bağlı; daha erken bir okuma erişim saatinde görünürdü. Sınır: KAYIT.md düz bir dosyadır, dışarıda zaman damgası yoktur ve saatler değiştirilebilir. Etiketler aynı zamanda zip içinde duruyordu. Bu yüzden kanıt güçlü ama kesin değildir.
- **Sözleşme** 00.07.57'de bitti, indirme betiği 00.06.43'te yazıldı; özeti 00.39'da, videolar çıkarıldıktan sonra kaydedildi. Görüntüye bakılmadığı yalnız beyana dayanır.
- **R0A = R0** doğru; dosyalar bayt bayt aynı. Ama R0A kuralı yalnız sıkabiliyor, gevşetemiyor. R0 olaysız kayıtta 8,1 dk/saatteydi, 10'a kadar gevşetilseydi F1 0,821 olurdu. T1 ise taşınan eşikle 12,3, T0 12,8 dk/saat veriyor; ikisi de 10 dk/saat sınırını aşıyor. Karşılaştırma ön kayda uygundur ama "ayarlanan kurallar" burada ayarlanmamış kurallardır.
- **Bir karelik uzunluk farkı** zararsız: 150 videonun hepsinde etiket bir kare kısa. Etiketi bir kare kaydırmak ya da son etiketi uzatmak F1'i en çok 0,0001 değiştiriyor, yakalama sayıları aynı.

## 4. Kazancın kaynağı

**T1'in R0'a üstünlüğünün tamamı daha gevşek çalışma noktasından geliyor (T1'in kendi yanlış uyarı düzeyinde R0 0,832, T1 0,826); T0'ın kullanılan eşikteki üstünlüğü de tamamen öyle (0,833'e 0,834), ama T0 yanlış uyarı 10 dk/saat ve altına çekildiğinde R0'dan gerçekten iyi.**

Nedeni basit. T0, tür başına eşiği değiştirilmiş hazır kurallarla kare kare aynıdır: bekleme 0,286, koşma 0,260, kavga 0,239, bisiklet ve fırlatmada sıfırın üstündeki her puan. Bekleme eşiği kabaca 10 saniyeden 5,8 saniyeye inmiş oluyor. iitb'de uyarı süresinin çoğu bekleme kuralındandır (R0'da 29,9, T0'da 35,3 dk/saat). Sonuç çoğunlukla bekleme kuralını ölçüyor.

## 5. KAYIT.md sonuç bölümünde düzeltilmesi gerekenler

1. **"T1 ayarlanan kurallardan üstün."** Ön kayıttaki ölçüte göre doğru, içerik olarak abartılı. R0A ayarlanmadı; eşit yanlış uyarıda üstünlük yok, 10 dk/saatte T1 geride. Bu cümle koşulsuz aktarılmamalı.
2. **"T1'in üstünlüğü büyük ölçüde gevşeklikten."** Az söylüyor: tamamı.
3. **"T0'ınki dar sınırda da sürüyor."** 10 ve 5 dk/saatte doğru. Eksik olan: T0'ın gerçekten kullanılan eşiğinde üstünlük sıfır.
4. **"Karar modelinin katkısı gösterilemedi."** Doğru ama eksik. Eşit yanlış uyarıda 10 dk/saat ve altında model sonucu anlamlı biçimde kötüleştiriyor (−0,040, −0,063, −0,077).
5. **"T1 − Ce: yerini tuttuğu gösterilemedi."** Doğru. Eklenmeli: Ce daha az yanlış uyarı veriyor (9,7'ye 12,3); 12,3 dk/saatte fark −0,015 [−0,029; −0,001], 10 dk/saatte −0,032 [−0,058; −0,009]. T1 burada geride.
6. **Söz verilen ölçütler yazılmamış.** Plan yanlış uyarı ve AUC'yi de istiyordu; bunlar yalnız `puan.txt`'de. Taşınan eşikler 10 dk/saat sınırını aşıyor. AUC'de T1 (65,5) R0'ın (68,4) ve T0'ın (68,7) altında.
7. **Taban uyarısı zayıf.** R0, hiç susmayan tabandan ayırt edilemiyor (+0,007 [−0,037; +0,049]). T1 tabanı yalnız 0,064 geçiyor. Uyarıları zamanda rastgele kaydırınca bile F1 T1 için 0,742, T0 için 0,749 çıkıyor.
8. **Eşit yanlış uyarı farklarının aralıkları yazılmamış;** `ek2.json`'da var.
9. **"Bağımsız hesap"** yalnız F1 formülünü denetliyordu, aynı puan dosyalarını okuyordu. Kolların kendisi ilk kez bu denetimde baştan kuruldu (R0, T0, T1).
10. **Kapsam yazılmalı:** tek kamera, canlandırma olaylar, ortanca olay 18 saniye, karelerin %60'ı olaylı. Aralıklar yeni sahalara genellenemez.

**4. yorum kuralı için:** 1. madde biçimsel olarak sağlandı, ama üstünlük çalışma noktasından geldiği için T1'i ana tasarım yapmaya tek başına dayanak olmamalı. Bu kümede modelsiz T0 en az T1 kadar iyidir.
