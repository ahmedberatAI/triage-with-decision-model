# Karar modeliyle uyarı triyajı

**Jetson AGX Xavier üzerinde, buluta bağlanmadan kamera uyarısı. Kurallar sınırlarını olaysız kayıttan kendileri ayarlar; 9 milyar parametreli karar modeli, kuralı olmayan bir tür tek cümleyle eklenene kadar uyur.**

![Solda hazır kurallar yürüyen insanları dans ediyor sayar. Ortada aynı anda kalibre kurallar susar. Sağda tek cümleyle karar modeli motosikleti ve aracı bildirir](docs/overview.png)

*(a) Hazır kurallar yürüyenleri dans ediyor sayar ve olaysız her saatin 54,6 dakikasını uyarıda geçirir. (b) Aynı an, etiketsiz kalibrasyondan sonra: 3,6 dakika (bu saha, kalibrasyonun yapıldığı iki sahadan biridir). (c) Kuralı olmayan tür tek cümleyle eklenir; 99 tekerlekli araç olayının 80'i yakalanır.*

**[Rapor (PDF)](docs/report.pdf) · [Sunum (PDF)](docs/slides.pdf) · [Gösterim videosu](docs/demo.mp4) · [English](README.md)**

## Ne yapıyor?

Kameralarda nesneyi algılamak kolaylaştı; güç olan, görülenin uyarı gerektirip gerektirmediğine karar vermek. Bugün bu kararı, her sahada elle ayarlanan sayısal sınırlar verir. Burada iş iki yola bölünür ve puanları hiç karışmaz:

- **Bilinen türler: kalibre kurallar.** Her kural puanı, olaysız kayıtta ne kadar seyrek görüldüğüne çevrilir; geriye tek bir eşik kalır. Etiket, eğitim ve bulut gerekmez.
- **Kuralı olmayan tür: karar modeli.** Karttaki 9 milyar parametreli model, görevlinin cümlesini ve son bir saniyenin ölçümlerini okur. Metin üretmez; yanıt, tek ileri geçişten sonra seçeneklerin olasılığıdır. Her türün kuralı varsa uyur ve GPU'yu algılayıcıya bırakır.

"Bulutsuz" sözü kurulum ve çalışma için geçerlidir. Kod ve hazır kurallar Claude yardımıyla yazılmıştır.

## Sonuçlar

Projede hiç kullanılmamış bir kamerada, IITB-Corridor'da (150 video, 153 olay) bir kez sınandı. Yöntemler ve eşikler veri indirilmeden yazıldı, etiketler bütün kararlar hazır olduktan sonra açıldı.

![Saatlik yanlış uyarıya göre yakalanan olay ve olay F1. Kalibre kurallar saatte 5 ile 10 dakika arasında öndedir](docs/false_alert_curve.png)

*Bu karşılaştırma etiketler açıldıktan sonra eklenmiştir.*

| Aynı yanlış uyarıda | Yakalanan, 10 dk/saat | F1 | Yakalanan, 5 dk/saat | F1 |
|---|---|---|---|---|
| Hazır kurallar | 142 | 0,821 | 94 | 0,671 |
| **Kalibre kurallar (bu çalışma)** | **149** | **0,840** | **119** | **0,760** |
| Kural + model (ilk düzenimiz) | 135 | 0,799 | 100 | 0,683 |
| Bulut modelinin yazdığı kurallar | 147 | 0,832 | 91 | 0,660 |
| Benzetimle eğitilen küçük ağ | 138 | 0,801 | 93 | 0,657 |
| *Hiç susmayan sistem (60 dk/saat)* | *153* | *0,762* | *153* | *0,762* |

| Kartta | Sonuç |
|---|---|
| 9 milyar parametreli modelin tek kararı | **6,64 s → 0,90 s** (sabit istem bellekte, on bir soru yerine tek soru, FP16 ağırlık) |
| Kareden kural kararına, model uykuda | ortanca 34 ms, GPU %36 |
| Kareden model kararına, algılayıcıyla aynı GPU'da | ortanca 938 ms, 95. yüzdelik 998 ms |
| Kesintisiz çalışma | kamera hızında 62 dakika, 2.177 model kararı, kayıp kare yok, 2 saniyeyi aşan yok |
| Çalışırken eklenen cümlenin hazır olması | 8 canlı değişiklikte ortanca 1,7 s |
| Nesne adı söylemeyen tek cümle, 99 gerçek olay | **80** olay (Türkçe cümle: **79**) |

## Tutmayanlar

- **Bilinen türlerde 9 milyar parametreye gerek yok.** İlk düzenimiz modelin puanını kurallara ekliyordu. Önceden kaydedilen testi geçti (ayarlanan kurallara göre F1 farkı +0,057; %95 güven aralığı +0,030 ile +0,088), ama modelsiz hâli aynı sonucu verdi, eşit yanlış uyarıda ise model sonucu düşürdü. Son düzen bu görüldükten sonra seçildi; bütünü ayrı bir kümede sınanmadı.
- **Saatte 5 dakikada F1, hiç susmayan sistemi geçmiyor.** Bu kümede karelerin çoğu olaylı olduğu için taban yüksektir. Saatte 10 dakikada kalibre kurallar tabanın üstündedir (+0,077; +0,047 ile +0,111). 4,5 dakikanın altında üstünlükleri kalmaz.
- **Her sahada en iyisi değil.** Üç küçük sahada (UCSD, BEHAVE, CAVIAR) küçük ağ (0,777) ve bulutun yazdığı kurallar (0,730), kalibre kuralların (0,673) önündeydi.
- **Eklenen tür yalnızca bir nesneyse 22 milyon parametreli bir gömme modeli daha iyi bir seçim** (F1 0,830'a 0,796). 9 milyarlık model koşma ya da düşme gibi nesne olmayan türleri de okuyabilir, ama orada 84 olayın 36'sını, baştan yazılmış kurallar 58'ini yakaladı.
- **Model her cümleyi anlamıyor.** Altı günlük durumdan üçünü tanıdı, üçünü (kalabalık, oyalanan kişi, kapanan görüş) tanımadı.
- **Fiziksel kamera bağlanmadı**; kayıtlı video kamera hızında oynatıldı. Günlerce çalışma ve enerji ölçülmedi. Kart önceki haftalarda benzer yük altında birkaç kez erişilemez oldu, nedeni bilinmiyor; yukarıdaki uzun koşuda böyle bir kesinti olmadı.

## Önceki sürüm

![Jetson AGX Xavier üzerinde canlı kayıt: sistem çalışırken Türkçe bir cümle eklenir; ardından kaykay, motosiklet ve minibüs bildirilir](docs/demo.gif)

*Kartın kendi kaydı, hızlandırılmış; önceki düzenle alınmıştır. Kuralı olmayan türün yolu son düzende aynıdır.*

Ocak 2027'ye kadar bilinen türlerin kurallarını kurulumda bir bulut modeli yazıyordu. Tek sınıf ve kare tahmini yöntemleriyle karşılaştırmayı da içeren o sürüm duruyor: [rapor](docs/previous/report.pdf), [sunum](docs/previous/slides.pdf), kaynak `rapor/sonuc_raporu.tex`.

## Depo

| Yol | İçerik |
|---|---|
| `kod/` | Algılayıcı, takipçi, ölçümler, kurallar, karar modeli. Kılavuz: [`kod/README.md`](kod/README.md) |
| `kod/motor/` | llama.cpp üzerinde C++ karar motoru ve iki küçük yama |
| `kod/ON_KAYIT.md` | Önceki sürümün zaman damgalı defteri |
| `deney_kural_bilen/` | Son düzen: kalibrasyon, IITB-Corridor sınaması, kart koşuları. Kılavuz: [`deney_kural_bilen/README.md`](deney_kural_bilen/README.md) |
| `sonuclar/` | Önceki rapordaki sayıların dayandığı sonuç dosyaları |
| `rapor/` | LaTeX kaynakları, tablo ve şekilleri üreten betikler, metindeki sayıları sonuç dosyalarıyla karşılaştıran denetleyiciler |

Yeniden üretme adımları ve veri kümelerinin resmî adresleri [İngilizce sayfada](README.md#reproduce) ve [`kod/README.md`](kod/README.md) dosyasındadır. Videolar burada dağıtılmaz.

Önceki sürümün ham iz dökümleri, 100.000'den fazla model kararı ve canlı koşu kayıtları Hugging Face'te [veri kümesi](https://huggingface.co/datasets/ahmedberatt/triage-with-decision-model-data) olarak, eğitilen rakip modeller [model deposunda](https://huggingface.co/ahmedberatt/triage-with-decision-model) durur.


## Lisans

Kod ve metin [MIT](LICENSE) lisanslıdır. Videolar, karar modeli, YOLO11 (AGPL-3.0), DeepStream ve llama.cpp kendi lisanslarına bağlıdır. Rapor ve gösterimdeki kareler ShanghaiTech Campus, CUHK Avenue ve IITB-Corridor kümelerindendir; baş bölgeleri bulanıktır.

Ahmed Berat Özer, Ankara Üniversitesi, dönem projesi. Kodun, deneylerin ve metnin hazırlanmasında Claude (Anthropic) kullanılmıştır; içeriğin sorumluluğu yazara aittir.
