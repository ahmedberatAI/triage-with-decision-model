# Kod kılavuzu: etiketsiz kamera uyarı triyajı (Jetson AGX Xavier)

> Bu kılavuz ortak hattı ve projenin önceki düzenini (kuralları bulut modelinin yazdığı) anlatır. Son düzen: [`../deney_kural_bilen/README.md`](../deney_kural_bilen/README.md).

Sistem bir kamera akışını her karede algılayıcı ve takipçiden geçirir, izleri ölçümlere ve kısa bir özete çevirir. Uyarı kararını iki yol paylaşır: kurulumda bilinen türler, bir bulut modelinin sahanın yazılı tarifinden bir kez yazdığı kurallarda (her kare, işlemcide); sonradan eklenen türler, cümleyi kartta kendisi okuyan 9 milyar parametreli karar modelinde (1,5 saniyede bir). İlk tasarım iki yolun puanını her kararda ortalıyordu (SC30); önceden dondurulan testte üstünlüğü gösterilemeyince iş bölümüne geçildi.

## 1. Klasörler

| Klasör | İçerik |
|---|---|
| `kod/` | Bütün program. Betikler `~/proje/kod` ve `~/proje/sonuclar` yollarını bekler: depoyu `~/proje` adıyla klonlayın ya da bağlayın |
| `kod/sozlesme/` | Saha sözleşmeleri (sahnenin tarifi ve uyarı türleri) ile özetin nasıl okunacağını anlatan kılavuz |
| `kod/kurallar/` | Dil modelinin yazdığı kurallar (`c_*.json`), etiketsiz eşikler (`son_esikler.json`), dondurma listesi |
| `kod/motor/` | Karttaki çıkarım motoru: llama.cpp üzerinde `karar_motoru.cpp` ve iki küçük yama |
| `kod/devam_24aralik/` | Dondurulmuş testin betikleri: rakip eğitimi, temiz test, denetim, dizgi |
| `kod/devam_29aralik/` | Cümle deneyleri ve iş bölümü: kavram cümleleri, sonradan eklenen tür, küçük gömme rakipleri, kartta çalışırken sözleşme değiştirme, hızlandırma adımları, yeni gösterim videosu |
| `kod/ON_KAYIT.md` | Zaman damgalı kayıt defteri. Her tanım ve değişiklik, puandan önce mi sonra mı yazıldığı belirtilerek burada durur |
| `sonuclar/` | `dumps/` iz dökümleri, `etiketsiz/` kart kararları, `pc/` bilgisayar kararları ve tablolar, `canli_son_*` canlı koşular |
| `rapor/` | LaTeX kaynağı, tablo ve şekil üreticisi, gösterim videosu |

## 2. Akış

```
kamera / video
  └─ ds_dump.py        YOLO11s (TensorRT FP16) + NvDCF, DeepStream 6.3; kare başına kutu ve iz (JSONL)
      └─ features.py   yalnızca geçmişe bakan 33 ölçüm
          ├─ rules.py           referans: elle verilmiş sayısal sınırlar (R0; etiketle ayarlanmış hâli R)
          ├─ kurallar_c.py      C: sözleşmeden bir kez yazılan kurallar, her kare
          └─ ozet.py            bir saniyelik iz özeti (JSON)
              └─ karar.py (kart) / pc_kos.py, s1_kos.py (bilgisayar)   9B karar modeli, seçenek olasılıkları
                  └─ sc_kol.py  iki katmanın log-olasılık ortalaması = birleşim, ilk tasarım (SC30)
```
Canlı çalışmada birleşimi `ds_dump.py --canli --decision sc` (`canli2.py`), iş bölümünü `devam_29aralik/ds_dump3.py` (`canli3.py`) kurar. `canli3.py` sözleşmeyi sistem durmadan değiştirebilir (`EKLE=<sözleşme>@<saniye>`).

## 3. Raporun sayıları hangi dosyadan gelir?

| Rapor | Üreten | Çıktı |
|---|---|---|
| Ana tablo, fark grafiği (geliştirme) | `devam_24aralik/gelistirme.sh` → `temiz_test.py` | `sonuclar/pc/gelistirme.json` |
| Ana tablo, fark grafiği (yeni kümeler) | `devam_24aralik/temiz_son.sh` → `temiz_test.py` (bir kez) | `sonuclar/pc/temiz.json`, `temiz_ucsd.json` |
| Sonradan eklenen karşılaştırmalar (yazılan kurallar ve küçük ağ − ayarlanan kurallar) | `devam_24aralik/temiz_ek.sh`, `gelistirme_ek2.sh` | `sonuclar/pc/temiz_ek.json`, `temiz_ucsd_ek.json`, `gelistirme_ek.json` |
| Yanlış uyarı sınırına duyarlık tablosu | `devam_24aralik/butce_duyarlik.sh`, `butce_ek.sh` | `sonuclar/pc/butce_duyarlik.json`, `butce_temiz.json`, `butce_ek.json` |
| Etiket okuyucusuna duyarlık (düzeltilmemiş okuyucuyla aynı test) | `devam_24aralik/okuyucu_duyarlik.sh` | `sonuclar/pc/temiz_donmus_okuyucu.json` |
| UCSD'de karar modelinin kaçırdığı olayların nedeni | `devam_24aralik/kacan_ucsd.sh`, `kacan_kanit.sh` | ekrana; sonuç `ON_KAYIT.md` 24 Aralık 21.19 |
| İkinci, bağımsız hesap | `bagimsiz_denetim2.py gelistirme` / `temiz` | ekrana; ana sayılarla karşılaştırır |
| Rakipler (hareket, tek sınıf, kare tahmini) | `yaygin_rakipler.py`, `yaygin_oto.py` | `sonuclar/pc/<küme>_{H,NK,OK}.npz` |
| Sözleşme değişikliği tablosu | `sozlesme_testi2.py` | `sonuclar/pc/sozlesme2_S30.json` |
| Xavier tablosu, gecikme şekli | `ds_dump.py --canli` kayıtları, `canli_f1.py` | `sonuclar/canli_son_*`, `sonuclar/pc/canli_f1.json` |
| Metindeki ek sayılar (yakalanan olay, iki katmanın ortak yanılgısı, tek kuralın payı) | `devam_24aralik/ek_sayilar.sh` | `sonuclar/pc/ek_sayilar.json`, `ek_sayilar_temiz.json` |
| Tek kavram cümlesi, gerçek olaylar (D1) ve sonradan eklenen tür (D3) | `devam_29aralik/kavram_kos.sh`, `ck_skor.sh`, `kavram_deger.sh` | `sonuclar/pc/kavram_video.json` |
| Kategori cümleleri (D2), günlük durumlar (D5) | `kavram_metin.sh`, `gunluk_dil.sh` | `sonuclar/pc/kavram_metin.json`, `gunluk_dil.json` |
| Küçük gömme modelleri | `gomme_rakibi.py`, `gomme_video.sh` | `sonuclar/pc/gomme_rakibi.json`, `gomme_video.json` |
| Kararı hızlandıran adımlar (kart) | `basamak.sh` | `sonuclar/c29_basamak/` |
| Üç düzenin canlı koşusu, sözleşme değiştirme (kart) | `canli3.sh`, `kuyruk2.sh`; özet `c29_f1.sh` | `sonuclar/c29_*`, `sonuclar/pc/c29_f1.json` |
| LaTeX tabloları ve şekilleri | `rapor/tablo_uret.py` (sayılar elle girilmez) | `rapor/tablo/`, `rapor/sekil/` |
| Metindeki sayıların denetimi | `rapor/sayi_denetimi.py`: her sayıyı sonuç dosyalarından yeniden hesaplar, metinde arar; `--kapsam` denetlenmeyen sayıları listeler | ekrana |
| Gösterim videosu | `devam_29aralik/demo_video2.py` (`video2.sh`) | `rapor/Canli_Gosterim_Xavier.mp4` |

## 4. Yeniden çalıştırma

Videolar bu depoda yoktur; veri kümelerinin sahiplerinden alınır (adresler ana sayfada). Ham iz dökümleri, model kararları ve canlı koşu kayıtları ayrı bir veri paketindedir. Üç arşiv `sonuclar/` klasörüne açılınca iki betik videosuz çalışır:

- `python rapor/tablo_uret.py`: rapordaki bütün tabloları, veriye dayanan şekilleri ve metindeki değişken sayıları yeniden yazar.
- `python rapor/sayi_denetimi.py`: metindeki sayıları sonuç dosyalarıyla karşılaştırır. Yayımlanmayan çalışma notlarına dayanan iki kontrol atlanır ve bu ekrana yazılır.

`kod/kurallar/dondurma_ozetleri.txt`, dokunulmamış kümelerin etiketleri açılmadan önce dondurulan 438 dosyanın SHA-256 özetidir. Bu depodaki 63'ünden 61'i listeyle aynıdır; `labels_yeni.py` ve `bagimsiz_denetim2.py` etiketler açıldıktan sonra değişti, nedeni ve yeni özetleri `kod/ON_KAYIT.md` içinde yazılıdır. Açık kopyada kullanıcı adı, cihaz adı ve yerel yollar genel karşılıklarıyla değiştirilmiştir.

Puanlama betikleri (`temiz_test.py`, `kavram_deger.py` ve benzerleri) ayrıca veri kümelerinin kendi olay etiketlerini ister.

Bilgisayar: Windows 11 üzerinde WSL Ubuntu 24.04, Python 3.12, PyTorch 2.11, transformers 5.12, 24 GB ekran kartı. Betikler `~/proje/kod` içinden `~/proje/ortam/venv/bin/python` ile çalışır.

```bash
python temiz_kollar.py shanghaitech avenue ucsd behave caviar   # etiketsiz eşikleri uygular, birleşimleri kurar
bash devam_24aralik/gelistirme.sh                               # geliştirme tablosu
bash devam_24aralik/denetim2.sh gelistirme                      # bağımsız ikinci hesap
python ../rapor/tablo_uret.py && bash devam_24aralik/dizgi.sh sonuc_raporu
python -X utf8 ../rapor/sayi_denetimi.py                       # rapordaki sayılar dosyalarla uyuşuyor mu
```
`temiz_son.sh` ikinci kez çalışmaz: `sonuclar/pc/temiz.json` varsa durur.

Kart: Jetson AGX Xavier 32 GB, L4T R35.6.5, DeepStream 6.3, Python 3.8, güç kipi MAXN.

```bash
bash motor/derle_motor.sh                                       # libkarar.so (llama.cpp 56354d9 + yamalar)
python3 gecikme.py --model ~/proje/model/openchoice-v2-compact-Q4_K_M.gguf   # karar süresi, yaklaşık bir dakika
bash canli_son.sh                                               # iki mimarinin canlı koşusu
```
```bash
MODELSIZ=1 bash devam_29aralik/canli3.sh kural_shanghaitech shanghaitech 24 shanghaitech VIDEO...      # yalnız yazılan kurallar
bash devam_29aralik/canli3.sh od_shanghaitech shanghaitech 24 shanghaitech_tekerlek VIDEO...            # iş bölümü: tekerlekli türler tek cümleyle
EKLE=shanghaitech_tekerlek_tr@11.1 bash devam_29aralik/canli3.sh gosterim shanghaitech 24 shanghaitech_davranis VIDEO   # çalışırken Türkçe cümle eklenir
```
(`devam_29aralik` içindeki kart betikleri `kod` klasörünün kökünde çalışacak biçimde yazıldı; karta kopyalarken köke konur.)

Algılayıcı ile 9B model birlikte çalıştığında kart dört kez kapandı ya da ağdan düştü; canlı koşular bu yüzden kısa parçalarla ve aralarda bekleyerek yapılır, sonuçlar her parçadan sonra yedeklenir.

## 5. Kolların adları

| Ad | Raporda | Anlamı |
|---|---|---|
| R0 / R0A | Hazır / ayarlanan kurallar | Varsayılan sınırlar / olaysız kayıtta boşa çalanlar sıkılmış |
| H, NK, OK | Hareket algılama, tek sınıf, kare tahmini | Yaygın etiketsiz yöntemler |
| C | Yazılan kurallar | Dil modelinin sözleşmeden bir kez yazdığı kurallar |
| S30 | Karar modeli | Eğitimsiz OpenChoice v2 Compact 9B |
| SC30 | Birleşim (ilk tasarım) | C ile S30'un puan ortalaması |
| K1, K1tr | Karar modeli, tek cümle | Tekerlekli türlerin yerine tek kavram cümlesi (İngilizce, Türkçe) |
| CK | Bulut modeli kural yazar | Aynı kavram cümlesinden bir kez yazılan kural |
| **od** (kart) | **İş bölümü** | Bilinen türler C'de, kuralı olmayan tür S30'da |
| S0, S0+, KD, SC0 | – | Aynı modelin önceki istem düzeni ve kademeli kullanımı |
| S1–S5, SC4, Ms, Msd | Benzetimle eğitilen seçenekler | `sanal_saha.py` sahneleriyle eğitilen ek ağırlıklar ve küçük ağlar |
| D, R, Rortak, M | Etiketle ayarlananlar | ShanghaiTech etiketleriyle ayarlanıp taşınan kollar |

Sondaki `e`, puanların etiketsiz eşik 0,5'e denk gelecek biçimde kaydırıldığını gösterir (`SC30e`).

## 6. Öz-testler

```bash
python selftest.py       # ölçümler, kurallar, ölçütler (yapay izler)
python selftest_s0.py    # özet, istem, birleşim, canlı döngü (model gerekmez)
```
