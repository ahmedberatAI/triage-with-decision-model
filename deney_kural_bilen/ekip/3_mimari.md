# Bulut modeli olmadan karar: tasarım ve eleştiri

Hiçbir model yüklenmedi, hiçbir etiket açılmadı. UCSD, BEHAVE ve CAVIAR'ın dosyalarına dokunulmadı; bu kümeler hakkında bildiğim yalnızca raporda ve deney defterinde yazanlardır. Aşağıda "ölçüldü" diye geçen sayılar, ShanghaiTech ve Avenue'nun **olaysız** kayıtlarından (61,6 + 10,2 dk) işlemciyle hesaplandı. Hesap, kayıtlı hazır kural sonucunu yeniden verdi: 15,9 ve 54,6 dk/saat (defterde 16,0 ve 54,6). Belirteç sayıları modelin kendi belirteçleyicisiyle bulundu; aynı yöntem eski öneki 596 belirteç saydı, rapordaki sayı da budur.

## Kısa cevap

- İlk taslak koşulmamalı. Kararı uzatıyor, modele çelişen bilgi veriyor ve büyük olasılıkla kural bayrağını kopyalatıyor.
- Önerim **üç şerit**: (G) güvenilir kural tek başına uyarır, model susturamaz; (H) kuşkulu kuralı model değerlendirir; (Y) kuralı olmayan cümleyi model tek başına değerlendirir. Puanlar ortalanmaz. Her şeridin ayrı bir yanlış uyarı payı vardır.
- Sayı karşılaştırmasını yazılım yapar. Model kural adını ya da "MET" sözcüğünü değil, ölçülen olguyu sözle okur.
- **Beklentim:** bilinen türlerde modelin katkısı küçük çıkabilir. Model, kuralların gördüğü ölçümlerin dışında hiçbir şey görmüyor. Asıl katkı kullanıcının eklediği cümlelerde beklenir. 6. bölümdeki ilk karşılaştırma bunu sınar.

## 1. İlk taslağın eleştirisi

**1.1 KB1 zaten denenmiş bir şeyi yineliyor.** Sınırı metne yazıp karşılaştırmayı modele bırakmak daha önce ölçüldü: hız sınırı 2/52, başka bir yazımla 1/40. Yeni özetle yapılan testte model kendisi karşılaştırınca 281/360, yazılım karşılaştırınca 357/360 pencere doğru çıktı. KB1 yeni bir şey öğretmez.

**1.2 Kopyalama tehlikesi, yok sayma tehlikesinden büyük.** Aynı testte yazılım "sınır aşıldı" yazınca model 180 pencerenin 180'inde uyardı. Yani yazılan olguya uyuyor. Ama olgunun yanıltıcı olduğu bir durum hiç sınanmadı. Taslakta Avenue'nun olaysız pencerelerinin **%98,2'sinde**, ShanghaiTech'inkilerin **%49,0'unda** en az bir "MET" yazıyor (ölçüldü). Üstelik bayrağın adı ile seçeneğin adı aynı sözcük ("dancing: MET" ve "C. dancing"); kopyalamak en kolay yol. Model bayrağa uyarsa saatte 54 dakikalık boş uyarı 1 saniye gecikmeyle geri gelir.

**1.3 Ters yöndeki tehlike.** "a rule can be met by a normal situation and can miss a real one" cümlesi iki yöne de izin veriyor ve ne zaman hangisine inanılacağını söylemiyor. Model bunu "kuralları boş ver" diye de okuyabilir. Hangisinin olacağı istemden bilinemez; etiketsiz bir sınama gerekir (6.1).

**1.4 Model aynı ölçümü iki kez, birbirini tutmayan biçimde görüyor.**
- JSON'daki kişi ölçümleri pencerenin **son karesindendir** (`ozet.py`). `rule_results` ise son 1,5 saniyenin **en yüksek** değeridir. Koşan kişi pencere ortasında çıktıysa JSON "1.4 m/s", kural satırı "MET" der.
- Kılavuz "last second", ek satır "last second and a half" diyor.
- Sınır aşılmış ama süre dolmamışsa puan 0,49'da kalır ve taslak **"not met, 100% of the limit"** yazar. ShanghaiTech'in olaysız pencerelerinin %20,1'inde, Avenue'nunkilerin %10,7'sinde bu çelişkili satır var (ölçüldü).

**1.5 Birimler ve yön.** "1.5 times the limit" uzaklık ve boy/en oranı gibi *küçük olunca* tetiklenen kurallarda ters anlaşılır. Kavga kuralının yüzdesi iki koşulun küçüğüdür; model hangisi olduğunu bilemez. Süre kuralları kare sayısıyla yazılmış (5 kare); kare hızı değişince anlamı değişir. Dans kuralı da öyledir: 25 kare/s'de tek karede %6'lık kutu oynaması sınırı aşmaya yeter, 10 kare/s'de %15 gerekir.

**1.6 Uzunluk.** ShanghaiTech'te kural satırı ortanca 168 belirteç ekliyor; önek 596'dan **961'e** çıkıyor. 175 belirteçlik JSON ile birlikte karar başına özet yaklaşık 347 belirteç olur:
- defterdeki bağıntı: 628 + 2,5 × 347 = **1,50 s**
- son canlı koşudan uydurduğum bağıntı: 636 + 1,89 × 347 = **1,29 s**

Bugünkü ortanca 0,97 s'dir. Karar aralığı 1,5 s olduğundan pay kalmaz.

**1.7 Tek geçişe sığmayan istek.** "Score the observation against the rules, then decide" iki adımlı bir akıl yürütme ister. Model ise düşünmeden tek harf seçiyor.

**1.8 KO1 eski hatayı yineliyor.** "Kural tetiklensin VE model onaylasın" bir kesişimdir; iki yol da ötekini susturabilir. Olayları 76'dan 59'a indiren düzenin sert hâlidir.

**1.9 Yorum kuralı.** "Farkın −0,02'den kötü olmaması" yalnız nokta tahminiyle söylenirse, bu kadar geniş aralıklarda şansla da sağlanır. Aralığın alt ucu da verilmeli.

**1.10 Raporla ilgili bir bulgu.** Rapor, dans kuralının boş uyarısını birbirini örten yayalara bağlıyor. Başka kişi ya da taşıt kutusu değen ve görüntü kenarına gelen herkes dışarıda bırakılınca Avenue'daki dans uyarısı 54,5'ten **23,0 dk/saate** iniyor, sıfıra değil; ShanghaiTech'te 42,5'ten 22,8'e. Örtülme nedenin yarısından biraz fazlası gibi duruyor; gerisi kuralın sınırının düşük olmasıdır. Yalnız örtülmeyi düzeltmek yetmez. (Direk ve ağaç gibi algılanmayan engeller bu hesaba girmez.)

## 2. Mimari seçenekleri

**A. Sözel olgulu tek soru.** Taslağın düzeltilmişi: tek soru, tek puan, kural sonuçları sözle. Basittir; ama son söz modelde olduğundan model susunca doğru kural uyarısı yine kaybolur.

**B. Üç şerit (önerilen).** Güvenilir kural tek başına uyarır; model yalnızca açık bir soru varken çağrılır. Yeni cümleyi kurulumda yine karttaki model bir ölçüme bağlar.

**C. Kartta derleme.** Model yalnız kurulumda çalışır: cümleyi seçmeli sorularla bir ölçüme bağlar, sonra yalnız kurallar çalışır. En hızlısı ve en sadesidir; ama çalışırken puanlayan bir karar modeli kalmaz ve ölçüme bağlanamayan cümle dışarıda kalır.

**Seçim: B.** İstenen şeyi (modelin algılayıcı çıktısını puanlaması) yapar ve iki yolun birbirini susturmasını yapısal olarak sınırlar. B, C'nin bağlama adımını da içerir; B sınamada düşerse geriye hazır bir C kalır.

## 3. Önerilen tasarımın tam tanımı

### 3.1 Yazılım her karede ne hesaplar

Kural kütüphanesi `rules.RULE_DEFS`'teki 12 etkin kuraldır. Kütüphaneye iki ölçüm eklenir; bunlar yalnız bir cümle bağlanınca çalışır: `crowd` (kişi sayısı / 10, 1,0 s) ve `alone` (tek kişinin görüldüğü kesintisiz süre / 5 s).

Her kural j için:
1. **Oran r**: ölçüm / sınır ("≤" koşulunda sınır / ölçüm). VE kuralında en küçük, VEYA kuralında en büyük oran. Üstten kırpılmaz.
2. **Süren oran x**: r'nin son h saniyedeki en küçük değeri. h saniyeyle yazılır (kare sayısı / 25): nesneler, koşma, kavga 0,20; düşme, zıplama, çok yakın 0,12; fırlatma 0,08; dans 0,32; bekleme 0,04.
3. Oran iki kez tutulur: **x_tüm** (herkes) ve **x_temiz** (yalnız temiz görülen kişiler).

**Temiz görülme:** kişinin kutusu son 1 saniyenin (düşmedeki boy kaybında 2 saniyenin) hiçbir karesinde görüntü kenarına değmemiş ve alanının %5'i ya da fazlası başka bir kişi, araba, otobüs ya da kamyon kutusuyla örtülmemiş olmalıdır. Kenar payı `ozet2._kenar` ile aynıdır. Kavgada iki kişinin birbirini örtmesi sayılmaz, yoksa kavga hiç temiz olamaz. Nesne, fırlatma, bekleme, çok yakın, kalabalık ve yalnız kurallarında x_temiz = x_tüm.

### 3.2 İki sınır: aday (A) ve güçlü (T)

İkisi de yalnız iki geliştirme sahasının olaysız kaydından bulunur. "Süre", iki sahanın dk/saat ortalamasıdır.
- **A_j**: 0,70'ten başlayarak, x_tüm ≥ A_j süresini 3 dk/saate ya da altına indiren en küçük değer. Artış adımı 0,05. A_j > T_j çıkarsa A_j = T_j alınır.
- **T_j**: 1,00'den başlayarak, x_temiz ≥ T_j süresini B_G/12 dk/saate ya da altına indiren en küçük değer. Başlangıçta B_G = 4. 6,0'a kadar bulunamazsa G şeridi o kurala kapanır.

| Kural | A | T (B_G = 4) |
|---|---|---|
| bisiklet, motosiklet, kaykay, koşma, kavga, fırlatma, zıplama | 0,70 | 1,00 |
| araba | 0,70 | 1,60 |
| çok yakın | 0,95 | 1,55 |
| düşme | 1,45 | 1,45 |
| bekleme | 3,75 | 5,45 |
| dans | 3,90 | 4,65 |
| kalabalık (yalnız bağlanınca) | 1,15 | 1,25 |

Yedi kural olduğu gibi kalıyor; gürültülü olan beşi kendiliğinden sıkılıyor. Hiçbir kural hazır sınırın altına **gevşetilmez**. Gevşetmenin yararlı olabileceğini yeni sahaların sonuçlarından biliyoruz; o bilgiyi kullanmamak için T tabanını 1,00'de tuttum.

### 3.3 Model ne zaman çağrılır

Pencere 1,5 saniyedir. Model ancak pencere **açıksa** çağrılır:
- pencerede sözleşmedeki bir kural için x_tüm ≥ A_j olmuşsa, ya da
- sözleşmede "nesne" diye bağlanmış kuralsız bir tür varsa (el arabası, bırakılan çanta) ve kişi dışındaki bir nesne pencerenin en az %30'unda görülmüşse.

Olaysız kayıtta açık pencere payı ShanghaiTech'te **%64**, Avenue'da **%37** (ölçüldü). Yalnız kural adayları sayılınca ShanghaiTech'te %34'tür; gerisi el arabası yüzündendir.

### 3.4 İstem

**Sabit önek** (bir kez işlenir; ShanghaiTech'te 477, Avenue'da 392 belirteç; eskisi 596 ve 511). `{...}` alanları sözleşmeden gelir. Sistem iletisi `karar.SISTEM` ile aynıdır.

```
<|im_start|>system
Apply the question to the state. Choose exactly one of the listed options. Respond with only its uppercase letter, with no explanation or reasoning.<|im_end|>
<|im_start|>user
<state>
Site: {scene}

Site contract. Raise an alert only in these situations:
- {tür adı}: {cümle}.
...

How to read the observation:
A detector and a tracker watched the last 1.5 seconds; no image is given. Software has already compared every measurement with its limit, so do not compare numbers yourself. Decide what the findings mean together and whether they fit a situation in the contract.
- "unusual" means rarely seen when nothing happens; "very unusual" means almost never seen when nothing happens.
- "clear view" findings are reliable. Findings marked "may be false" come from a body that was hidden or cut, so its shape, height and speed can jump although nothing happened.
- Things: "clearly seen", "probably" and "doubtful" say how sure the detector is.
- One finding can have several causes: a person riding something moves fast without running, and people walking side by side are close without fighting.
- Everything that is not listed was checked and is ordinary.

Observation now:
```

Sözleşmede `allowed` varsa bugünkü "Explicitly allowed at this site: ..." satırı aynı yerde kalır.

**Her kararda** (JSON yoktur):

```
People in view: {n} ({one person | a few | several | a crowd}).
Things in view: {nesne}; {nesne}.
Findings:
- {olgu}; {unusual | very unusual}; for {d} s; {görünüş}.
</state>

Question: Which alert of the site contract does the observation show?

Options:
A. none of the alerts
B. {tür 1}
...

Answer with one letter: A, B, ....
```

Soru metni `karar.secim_metni` ile harfi harfine aynıdır; eski kolla (S30) karşılaştırma böyle temiz kalır.

Doldurma kuralları:
- **Kişi sayısı** `ozet2`'nin `kisi` alanıdır. 0 `nobody`, 1 `one person`, 2–3 `a few`, 4–9 `several`, 10 ve üzeri `a crowd`.
- **Nesneler** `ozet2.olcum()["nesne"]` listesidir, en çok 4. Biçim: `bicycle (clearly seen, all the time, moving, with a person)`. Güven ≥0,60 `clearly seen`, 0,40–0,60 `probably`, altı `doubtful`. Görülme ≥%80 `all the time`, ≥%30 `part of the time`, altı `briefly`. Hız ≥0,5 m/s `moving`, 0 `standing still`, ölçülmediyse yazılmaz. Kişiyle birlikteyse `with a person`, değilse `nobody with it`. Nesne yoksa `none`.
- **Bulgular**: x_tüm ≥ A_j olan, nesne dışındaki kurallar; x/T'ye göre azalan sırada, en çok 4. Yoksa tek satır: `- Nothing stands out.`
- **Derece**: x_tüm < T_j ise `unusual`, değilse `very unusual`. Bu sözcükler hep B_G = 4'teki T ile seçilir; 3.6'daki ortak çarpan metni değiştirmez.
- **d**: x_tüm ≥ A_j durumunun (en çok 0,5 s boşlukla) kesintisiz sürdüğü süre; en çok 60.
- **Görünüş** yalnız koşma, düşme, kavga, zıplama ve dansta yazılır: `clear view` / `partly hidden by others, so this may be false` / `cut by the picture edge, so this may be false`. Ölçümün en yüksek olduğu andaki kişiye bakılır; ikisi birden varsa kenar yazılır.

| Kural | Olgu metni |
|---|---|
| koşma | `The fastest person moves at {v} m/s, faster than walking` (x<1) / `..., running speed` (x≥1) |
| bekleme | `One person has stayed around the same spot for {s} s` |
| düşme, boy kaybı | `A body became {p}% lower within two seconds` |
| düşme, yatma | `A body is as low as a lying person` |
| kavga | `Two people very close together move quickly against each other, {v} m/s` |
| fırlatma | `A small thing flies quickly through the picture` |
| zıplama | `A body moves up and down by {m} m` |
| dans | `A body changes its shape quickly` |
| çok yakın | `The largest person fills {p}% of the picture height` |
| kalabalık | `{n} people are in view at once` |
| yalnız | `Only one person has been in view` |

Örnek:

```
People in view: 6 (several).
Things in view: backpack (probably, part of the time, with a person).
Findings:
- A body changes its shape quickly; unusual; for 0.9 s; partly hidden by others, so this may be false.
```

Kuralın adı ("dancing") ve "MET" bilerek yazılmaz. Model, ölçülen olgudan sözleşme maddesine anlam yoluyla gitmek zorunda kalır; sözcük eşleştirerek kopyalayamaz.

### 3.5 Olasılıktan puana, üç şeritten tek uyarıya

z_A "uyarı yok" harfinin, z_j tür j'nin logitidir. Sıcaklık 1'dir.

- **Aday kümesi K**: modelin okuduğu pencerede x_tüm ≥ A_j olan türler.
- **Λ_H** = ln Σ_{j∈K} e^{z_j} − z_A. K boşsa H susar.
- **Λ_Y** = ln Σ_{bütün türler} e^{z_j} − z_A. Bu, bugünkü 1 − p₀ puanının log-olasılığıdır.

Karenin puanı:

```
G = max_j  σ( 4 · ln( x_temiz,j / T_j ) )     her karede, gecikmesiz (sözleşmedeki ve bağlanmış türler)
H = σ( Λ_H − θ_H )                            model kararı geldiğinde
Y = σ( Λ_Y − θ_Y )                            model kararı geldiğinde
puan = max(G, H, Y);   uyarı ⇔ puan ≥ 0,5
```

Tür: G ≥ 0,5 ise en yüksek G'nin türü; değilse H ≥ 0,5 ise K içindeki en yüksek z; değilse bütün türlerdeki en yüksek z. 4 katsayısı uyarıyı değiştirmez, yalnız sıralama ölçülerini (AUC) etkiler.

**Neden iki yol birbirini haksız yere susturamaz:**
- G'nin formülünde model yoktur. Temiz ve güçlü bir kural uyarısını model silemez; ekrana yalnızca "model katılmıyor" notu düşebilir.
- Y'nin formülünde kural koşulu yoktur. Pencere açıksa model, kural tetiklenmeden de uyarabilir.
- Model yalnızca kuşkulu kuralı durdurabilir: zayıf, örtülü ya da kenarda kalmış ölçümü. Bu bir ortalama değil, sınırları belli bir yetkidir. θ_H, θ_Y'den düşük çıkar; yani kural desteği modelden istenen kesinliği azaltır.

### 3.6 Eşikler: yalnız olaysız kayıt

1. A_j ve T_j 3.2'deki gibi bulunur (model gerekmez).
2. Model, iki sahanın olaysız kayıtlarındaki açık pencerelerde bir kez çalıştırılır.
3. θ_H, H şeridini tek başına 3·g; θ_Y, Y şeridini tek başına 3·g dk/saate ya da altına indiren en küçük değerdir (adım 0,05). B_G = 4·g olur, T_j buna göre yeniden bulunur.
4. Ortak çarpan g, üç şeridin **birleşimi** iki sahada ortalama 10 dk/saati aşmayacak en büyük değerdir (1,0'dan başlar, adım 0,1). Böylece toplam pay öteki kollarla aynı olur.
5. Yeni sahaya aynen taşınır. Dar sınır (5, 2, 1 dk/saat) için yalnız 4. adımdaki sayı değişir; gerekirse g 1,0'ın altına iner.

Yöntemin çalıştığını görmek için yeni istemin yerine kayıtlı S30 logitlerini koydum: g = 2,5; θ_H = −0,40; θ_Y = 0,45; birleşim 10,6 / 9,4 dk/saat; bunun G payı yalnız 1,8 / 2,8. **Bu θ değerleri yeni istem için geçerli değildir,** yeniden bulunacaktır.

### 3.7 Zaman

- **Her karede:** kurallar, temizlik, x değerleri, G şeridi. Uyarı bugünkü gibi ortanca 34 ms'de çıkar.
- **1,5 saniyede bir:** pencere kesilir. Açıksa model çağrılır. Karar, pencerenin sonundan 1,1 s sonra geçerli olur ve sonraki pencerenin sonundan 1,1 s sonrasına kadar sürer. Kapalı pencere de aynı kurala uyar: H ve Y, o pencerenin sonundan 1,1 s sonra sıfırlanır. Canlıda yeni pencere ancak model boşken kesilir; bir karar en çok 3 s geçerlidir.
- Uzun süren durumları model değil yazılım izler ("for 42 s"). Kararlar arasında yumuşatma yoktur.

### 3.8 Kullanıcının eklediği cümle

Operatör cümleyi ve 2–3 sözcüklük kısa bir ad yazar.

**Adım 1, sayı.** Cümlede sayı ve birim varsa (m/s, km/h, saniye, dakika, kişi) yazılım bunu düzenli ifadeyle alır ve sınır olarak kullanır: A = 0,70, T = 1,00. Karşılaştırmayı model yapmaz.

**Adım 2, bağlama.** Modele bir kez şu sorulur (261 belirteç; sistem iletisi ve `<state>` başlığı aynı):

```
An operator added a new alert for a camera site, in their own words:
"{cümle}"
Software can only measure the things listed in the options.
</state>

Question: Which measurement shows this situation best?

Options:
A. a certain kind of thing or vehicle is in view
B. how fast a person moves
C. how long a person stays around one spot
D. a body lies low or suddenly gets lower
E. two people push or move against each other
F. a small thing flies through the picture
G. a body moves up and down
H. a body keeps changing its shape
I. a person is so close that the view is blocked
J. many people are in view at once
K. only one person is in view
L. none of these

Answer with one letter: A, B, C, D, E, F, G, H, I, J, K, L.
```

**Adım 3, sonuç.** En olası seçeneğin olasılığı p ise:
- **B–K, p ≥ 0,80:** cümle o kurala bağlanır; G, H ve Y açılır. Ekranda ne ölçüleceği yazar ("aynı anda 13 ve üzeri kişi"); operatör iptal edebilir.
- **B–K, 0,50 ≤ p < 0,80:** yalnız H ve Y açılır.
- **A (p ≥ 0,50):** yalnız Y açılır. Nesneyi cümleye bağlama işini model her kararda yapar; bu zaten iyi çalışıyor (İngilizce kategori cümlelerinde 298/320).
- **L ya da p < 0,50:** uyarı kurulmaz; operatöre "bu kamera bunu ölçemiyor" denir.

Kurulumda, adı kütüphanede olmayan sözleşme maddeleri de aynı yoldan geçer. Hiçbir adımda internet gerekmez.

**Adım 4, kısa deneme.** B–K'ye bağlanan cümle için yazılım 3 "var" ve 3 "yok" özeti üretir, modele sorar. Üç "var"ın üçünde Λ_H ≥ θ_H değilse operatör uyarılır; uyarı yine kurulur, G şeridi çalışır.

### 3.9 Yapılacak kod işi

`kanit.py` (kişi başına oran, temizlik, x değerleri), `bulgu.py` (3.4'teki metin), `serit.py` (A, T, θ, g ve birleşim), `bagla.py` (3.8). `karar_motoru.cpp` değişmez: önek, özet ve soru üçlüsü aynı arayüze uyar. `features.py` değişmez; kişi başına değerler aynı formüllerle `FeatureExtractor`'dan türetilen bir sınıfta hesaplanır ve en yüksekleri eski sütunlarla karşılaştırılarak denetlenir.

## 4. Bilinen sakıncalar

| Sakınca | Ne oldu | Durum |
|---|---|---|
| Model sayı karşılaştırırken yanılıyor | Karşılaştırma yazılımda. Aynı yaklaşım daha önce 281/360'ı 357/360'a çıkardı | Kural ya da yazılı sayı varsa **giderildi** |
| Ortalama doğru kural uyarısını susturuyor | Ortalama yok; G şeridi modelden bağımsız | Temiz ve güçlü uyarıda **giderildi**; zayıf ya da örtülü uyarıda **azaldı** |
| Kişiler örtüşünce boş uyarı | Örtülü ölçüm G'ye giremez; gürültülü kuralların sınırı olaysız kayıtla yükselir. G'nin olaysız kayıttaki toplamı 0,7 / 1,2 dk/saat (B_G = 4; g = 2,5'te 1,8 / 2,8; hazır kurallarda 15,9 / 54,6) | Geliştirme sahalarında **büyük ölçüde azaldı**. Bedeli: gerçek dans ve uzun beklemenin çoğu artık modele kalıyor |
| Günlük dil ve toplu durumlar | Cümle bir kez ölçüme bağlanıyor; "a crowd" ve süre sözle yazılıyor | **Azalması bekleniyor, ölçülmedi.** "10 kişi = kalabalık" sınırı eski sınamanın tanımıyla aynıdır; o sınamada iyi sonuç tek başına kanıt sayılmaz |
| Karar ~1 s, GPU dolu | Güçlü uyarı 34 ms'de; model yalnız açık pencerede | Gecikme güçlü kuralda **giderildi**, kuşkuluda sürüyor. GPU yükü **azaldı** |
| Kurulumda bulut modeli | Kurallar hazır, bağlama kartta | Üründe **giderildi**. Genel kuralların ve istemin yazımında Claude'dan yararlanıldığı raporda yazılmalı |

## 5. Süre hesabı (Xavier, algılayıcı açık)

Dayanaklar: önek 596 belirteç 1.703 ms, yani 2,86 ms/belirteç. Son canlı koşuların kayıtlarından (121 karar, 110 belirteçlik aynı soru) model süresi = 636 + 1,89 × özet belirteci. Defterdeki eski bağıntı 628 + 2,5 × özet belirteci.

| Özet | Belirteç | Canlı bağıntı | Eski bağıntı |
|---|---|---|---|
| Hiçbir bulgu yok | 32 | 696 ms | 708 ms |
| Bir bulgu, bir nesne | 66 | 761 ms | 793 ms |
| Üç bulgu, üç nesne, 12 kişi | 165 | 948 ms | 1.041 ms |
| Bugün (JSON, ortanca) | 183 | 982 ms (ölçülen 975) | 1.086 ms |
| İlk taslak KS1 | ~347 | 1.292 ms | 1.496 ms |

- Kareden karara için yaklaşık 30–45 ms eklenir: tipik **0,8 s**, yoğun sahnede **1,0–1,1 s**.
- Uyarı: canlı bağıntı 137–231 belirteç arasında ölçüldü. 32 ve 66 için uzatmadır; kartta ölçülmelidir.
- Modelin meşgul olduğu süre, olaysız sahnede: Avenue 0,37 × 0,76 / 1,5 = **%19**; ShanghaiTech 0,64 × 0,76 / 1,5 = **%32**. Bugün 0,98 / 1,5 = %65. Olay sırasında pencerelerin hepsi açık olabilir; en kötü durum %63–70'tir.
- Önek: 477 × 2,86 = **1,36 s** (bugün 1,70 s). Cümle ekleme = bağlama ≈ 261 × 2,86 = 0,75 s + yeni önek ≈ 1,45 s → **yaklaşık 2,2 s**; bugün 1,8 s. Altı özetlik deneme buna yaklaşık 4,5 s ekler ve arka planda yapılır.

## 6. Sınama

### 6.1 Önkoşul: bayrak çevirme (etiketsiz)

Hiçbir bulgusu olmayan 60 olaysız pencere alınır; yalnız metin değiştirilir (ShanghaiTech sözleşmesi, 240 karar):
- **K1:** `...running speed; very unusual; for 2.0 s; clear view`
- **K2:** aynısı, `cut by the picture edge, so this may be false`
- **K3:** K1 + `bicycle (clearly seen, all the time, moving, with a person)`
- **K4:** hiçbir bulgu yok

Okuma (z_koşma − z_A):
- K1'de pencerelerin %80'inden azında sıfırın üstündeyse model bulguları **yok sayıyor**.
- K1 → K2 ve K1 → K3 düşüşlerinin ortancası 0,5'in altındaysa model bulguları **kopyalıyor**.
- K4'te %5'ten çoğunda sıfırın üstündeyse model **uyduruyor**.

Üçünden biri olursa H şeridi kapatılır, payı G'ye verilir ve bu böyle raporlanır. İstem sonuca bakılarak düzeltilmez.

### 6.2 Kollar (en çok beş; hepsi olaysız kayıtta 10 dk/saat)

| Kol | Tanım | Neyi gösterir |
|---|---|---|
| **U0** | Yalnız G; payın tamamı kurallarda. Model yok | **Asıl rakip.** Olaysız kayıtta 5,4 / 13,9 dk/saat (ölçüldü) |
| **U1** | Önerilen düzen | |
| **U2** | U1, ama model eski istemi okuyor (kayıtlı S30 logitleri) | Kural bilgisini sözle vermenin etkisi. Yeni koşu istemez |
| **U3** | U1, ama model kararları aynı videoda yarım video boyu kaydırılmış | Kazanç kararın içeriğinden mi, yalnızca fazladan uyarı süresinden mi? Yeni koşu istemez |
| **Ce** | Bulutun yazdığı kurallar, 0,39 | Kaldırılan parçanın yerini tutuyor mu? |

Ölçü: olay F1, yakalanan olay, şerit başına yanlış uyarı süresi.

**Fikri çürüten sonuçlar:**
1. U1 − U0 aralığı sıfırı içeriyorsa "karar modeli bilinen türlerde katkı veriyor" denmez. Fark +0,02'nin de altındaysa ürün **seçenek C** olmalıdır: kalibre edilmiş kurallar + kartta bağlama.
2. U1, U3'ü geçmiyorsa kazanç modelin yargısından değil, fazladan uyarı süresindendir.
3. U1, U2'yi geçmiyorsa "kuralları bilen model" düşüncesi yanlıştır; yararı şeritler sağlıyordur.
4. Bulutun yerini tuttuğu ancak U1 − Ce farkının **aralığının alt ucu** −0,02'nin üstündeyse söylenir. Nokta tahmini yetmez.

Beş kümenin etiketleri açılmış olduğundan buradaki her sonuç keşif niteliğindedir. Doğrulama, etiketi hiç açılmamış bir kümede bir kez yapılmalıdır. Deney defterine göre NWPU Campus bunun için ayrılmıştı; etiketinin hâlâ kapalı olduğu ayrıca denetlenmeli.

**Cümleler için ayrı sınama:** bağlama sorusu, yeni yazılmış ve ölçüm adı geçmeyen en az 40 cümleyle (İngilizce ve Türkçe) denenir. En az %80 doğru bağlama yoksa otomatik bağlama kapatılır; operatör ölçümü listeden kendisi seçer.

## 7. Çözülmeden kalanlar

- **Yeni bilgi yok.** Model görüntüye bakmaz. Algılayıcının görmediği ya da 33 ölçüme yansımayan olayı hiçbir şerit yakalayamaz; kavga ve fırlatma zayıf kalır.
- **Zayıf ama gerçek olaylar.** Örtülü bir koşu ya da normalden az farklı bir dans yalnız H'ye bağlıdır. Model orada yanlış susarsa olay kaçar.
- **Eşiklerin dayanağı dar.** İki saha, 71,8 dakika. Güçlü sınır Avenue'da birkaç saniyelik görüntüye dayanır. Bu sahalardan çok farklı bir kamerada kısa bir olaysız kayıtla yenilenmesi daha doğrudur.
- **Arabanın sınırı** büyük ölçüde tek bir otoparklı sahneden geliyor. Gerçek çözüm bölge çizimidir; bu tasarımda yoktur.
- **Kare hızı.** Dans ölçümü tek karelik değişime bakar; 25 kare/s'de bulunan sınır 10 kare/s'ye taşınmaz.
- **Olaysız kaydın gerçekten olaysız olması.** Avenue'nun sayfası, eğitim videolarında az sayıda olağan dışı an bulunduğunu söylüyor; sınırlar bu yüzden biraz yüksek olabilir.
- **Sonradan izin verme.** Bir davranışa izin vermek cümleyle güvenilir değil; tür sözleşmeden çıkarılmalı, böylece kuralı da kapanır.
- **Kopyalama tam kalkmaz.** "running speed" sözü de bir ipucudur. 6.1 bunu ölçer, önlemez.
- **JSON'un kalkması.** Model artık yalnız öne çıkan bulguları görür. Sıradan ölçümlere dayanan, bağlanmamış bir cümle bundan zarar görebilir.
- **Kartın kararlılığı.** Kart birlikte yük altında birkaç kez ağdan düştü. Daha az model çağrısı yükü azaltır, ama nedeni bilinmeden çözüldüğü söylenemez.
