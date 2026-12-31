# Karar modeliyle uyarı triyajı

**Kameraya neyin önemli olduğunu tek cümleyle söyleyin. Jetson AGX Xavier üzerindeki 9 milyar parametreli karar modeli, internete bağlanmadan, yaklaşık iki saniye içinde onu izlemeye başlar.**

![Jetson AGX Xavier üzerinde canlı kayıt: sistem çalışırken Türkçe bir cümle eklenir; ardından kaykay, motosiklet ve minibüs bildirilir](docs/demo.gif)

*Kartın kendi kaydı, hızlandırılmış. 11. saniyede tek bir Türkçe cümle eklenir. Kural yazılmaz, eğitim yapılmaz, sistem durmaz. Cümle hiçbir nesnenin adını söylemez, yine de kaykay, motosiklet ve minibüs bildirilir. [Videonun tamamı](docs/demo.mp4) · [Rapor (PDF)](docs/report.pdf) · [Sunum (PDF)](docs/slides.pdf) · [English](README.md)*

## Ne yapıyor?

Kameralarda nesneyi algılamak kolaylaştı; güç olan, görülenin uyarıya değip değmediğine karar vermek. Bugün bu kararı, her sahada elle ayarlanan sayısal sınırlar verir. Burada saha düz cümlelerle tarif edilir; saha etiketi toplanmaz, model eğitilmez.

Bir dil modelinin bilgisi kenar cihaza iki yoldan taşınır:

- **Derleme.** Güçlü bir bulut modeli sahanın tarifini kurulumda bir kez okur ve kural yazar. Cihazda yalnızca kurallar çalışır.
- **Yorumlama.** 9 milyar parametreli karar modeli cihazın içinde durur ve cümleyi kendisi okur. Metin üretmez; yanıt, tek ileri geçişten sonra seçeneklerin olasılığıdır.

Son tasarım bir iş bölümüdür: kurulumda bilinen türler yazılan kurallara, sonradan tek cümleyle eklenen türler karar modeline gider. Karar modeli gerekene kadar uyur.

## Sonuçlar

| Ölçüm | Sonuç |
|---|---|
| 9 milyar parametreli modelin Xavier'deki tek kararı | **6,64 s → 0,90 s** (sabit istem bellekte, on bir soru yerine tek soru, FP16 ağırlık) |
| Algılayıcıyla aynı GPU'da, kareden model kararına | ortanca 1,00 s; 121 kararın en uzunu 1,24 s |
| Çalışırken eklenen cümlenin hazır olması | 21 canlı değişiklikte ortanca 1,8 s, kaybolan kare yok |
| Hiçbir nesnenin adını söylemeyen tek cümle, 99 gerçek tekerlekli araç olayı | **80** olay (Türkçe cümle: **79**; beş ayrı cümle: 78) |
| Kartta canlı, 12 video | 27 olayın tümü; 11 tekerlekli olayın 11'i yalnızca tek (İngilizce) cümleyle |
| Yazılan ve hazır kurallar, canlı yanlış uyarı | saatte 8,6 ve 19,5 dakika (ShanghaiTech), 14,1 ve 56,0 dakika (Avenue) |

## Tutmayanlar

- **İlk tasarım kendi testini geçemedi.** İki yolu her kararda ortalamak, dokunulmamış üç kümede ayarlanan kurallardan üstün çıkmadı (olay F1 farkı +0,049; %95 güven aralığı −0,042 ile +0,145). Ölçüt, etiketler açılmadan kaydedilmişti.
- **Bilinen türlerde 9 milyar parametreye gerek yok.** Bulut modelinin bir kez yazdığı kurallar o kümelerde 81 olayın 76'sını, karar modeli 58'ini yakaladı.
- **Eklenen tür yalnızca bir nesneyse 22 milyon parametreli bir gömme modeli daha iyi bir seçim** (99 olayın 72'si, ama daha az yanlış uyarı ve daha yüksek olay F1'i: 0,830'a 0,796). Karar modelinin yeri, koşma ya da düşme gibi nesne olmayan türlerdir; orada 84 olayın 36'sını, baştan yazılmış kurallar 58'ini yakaladı.
- **Model her cümleyi anlamıyor.** Altı günlük durumdan üçünü her pencerede tanıdı, üçünü neredeyse hiç (kalabalık, oyalanan kişi, kapanan görüş). Türkçe kategori cümlelerinde yiyeceği hiç, mobilyayı çok az tanıdı.
- **"Canlı", kamera hızında oynatılan kayıtlı videodur.** Fiziksel kamera bağlanmadı. Koşular kısaydı: algılayıcı ile model birlikte çalışırken kart birkaç kez erişilemez oldu, nedeni bilinmiyor. Enerji ölçülmedi.

## Depo

| Yol | İçerik |
|---|---|
| `kod/` | Bütün kod. Kılavuz: [`kod/README.md`](kod/README.md) |
| `kod/sozlesme/`, `kod/kurallar/` | Saha tarifleri, bulut modelinin yazdığı kurallar, etiketsiz eşikler |
| `kod/motor/` | llama.cpp üzerinde C++ karar motoru ve iki küçük yama |
| `kod/ON_KAYIT.md` | Zaman damgalı defter: her tanım, puandan önce mi sonra mı yazıldığıyla birlikte |
| `sonuclar/` | Rapordaki her sayının dayandığı sonuç dosyaları |
| `rapor/` | LaTeX kaynağı, bütün tablo ve şekilleri üreten betik, metindeki sayıları sonuç dosyalarıyla karşılaştıran denetleyici (ikisi de ham veriyi ister) |

Yeniden üretme adımları ve veri kümelerinin resmî adresleri [İngilizce sayfada](README.md#reproduce) ve [`kod/README.md`](kod/README.md) dosyasındadır. Videolar burada dağıtılmaz.

Ham iz dökümleri, 100.000'den fazla model kararı ve canlı koşu kayıtları Hugging Face'te [veri kümesi](https://huggingface.co/datasets/ahmedberatt/triage-with-decision-model-data) olarak, eğitilen rakip modeller [model deposunda](https://huggingface.co/ahmedberatt/triage-with-decision-model) durur.


## Lisans

Kod ve metin [MIT](LICENSE) lisanslıdır. Videolar, karar modeli, YOLO11 (AGPL-3.0), DeepStream ve llama.cpp kendi lisanslarına bağlıdır. Rapor ve gösterimdeki kareler ShanghaiTech Campus ve CUHK Avenue kümelerindendir; baş bölgeleri bulanıktır.

Ahmed Berat Özer, Ankara Üniversitesi, dönem projesi. Kodun, deneylerin ve metnin hazırlanmasında Claude (Anthropic) kullanılmıştır; içeriğin sorumluluğu yazara aittir.
