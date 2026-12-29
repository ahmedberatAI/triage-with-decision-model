# Rakiplerin yayımlanmış sonuçları ve bizim kollar (24 Aralık 2026)

**Ölçü farkı:** Bizim 0,792 olay düzeyinde F1'dir. Okunan makaleler kare düzeyinde AUC (micro, bütün test videolarının kareleri birlikte) verir. Aşağıda bizim kollar da AUC ile hesaplandı (0,5 s Gauss yumuşatma; video başına normalleştirme yok; karar modeli kollarında 1098 ms gerçek gecikme var). Betikler: `kod/kare_auc.py`, `kod/rakip_olcusu.py`.

## 1. Kare düzeyinde AUC (%)

| Yöntem | Ne istiyor | ShanghaiTech (107 video) | Avenue (21 video) | Kaynak |
|---|---|---|---|---|
| UniVAD | aynı kameraların olaysız kayıtlarıyla eğitim | 89,3 | – | arXiv 2608.21854 (bağımsız ölçüm) |
| TrajVAD-P (kutu izi + poz) | aynı | 88,6 | – | arXiv 2605.21957 |
| TrajVAD-T (yalnız kutu izi) | aynı | 84,9 | – | arXiv 2605.21957 |
| MULDE (nesne düzeyi) | aynı | 86,7 | 94,3 | arXiv 2403.14497 |
| AI-VAD | aynı | 85,9 | 93,7 (dergi sürümü, TMLR 2025; ilk arXiv sürümünde 93,3) | arXiv 2212.00789 |
| STG-NF (poz) | aynı | 85,9 | – | arXiv 2211.10946 |
| AnomalyRuler | birkaç olaysız kare + VLM + LLM | 85,2 (bağımsız ölçüm 84,7) | 89,7 (bağımsız ölçüm 62,0; temel sürüm 70,9) | arXiv 2407.10299; 2608.21854 |
| LAVIDA | dış bölütleme verisiyle sahte olay eğitimi | 85,3 | – | arXiv 2602.19248 |
| AnyAnomaly | eğitim yok; uyarı metinle tanımlanır, 8B görü-dil modeli | 79,7 | 87,3 | arXiv 2503.04504 |
| **C (LLM'in bir kez yazdığı kurallar)** | eğitim yok | 83,3 | 78,9 | bu proje |
| **SC4 (C + karar modeli)** | eğitim yok (model benzetimle eğitildi) | 77,8 (gecikmesiz 80,9) | 75,7 (gecikmesiz 78,1) | bu proje |
| **S4 (karar modeli tek başına)** | aynı | 71,1 (gecikmesiz 77,7) | 72,2 (gecikmesiz 76,5) | bu proje |
| **Msd (benzetimle eğitilen küçük ağ)** | aynı | 83,4 | 68,9 | bu proje |
| **C + Msd** | aynı | 84,5 | 73,3 | bu proje |
| **R0 (hazır kurallar)** | eğitim yok | 79,0 | 58,6 | bu proje |

- Yeni kamerada yeniden eğitilmezse eğitimli yöntemler düşüyor: Jigsaw Avenue 92,2 → 62,9, ShanghaiTech 84,3 → 59,3; STEAL-Net Avenue 87,1 → 54,3, ShanghaiTech 73,7 → 51,7 (AnyAnomaly, Tablo 6).
- %96–98'lik ShanghaiTech sonuçları (RTFM, CLIP-TSA) video etiketiyle eğitilen yöntemlere ve 199 videoluk başka bir bölmeye aittir; o bölmede video başına tek puan bile %98,35'e çıkabiliyor, 107 videoluk bölmede en çok %75,78 (arXiv 2608.21854).

## 2. En yakın rakip: AnyAnomaly, aynı tür etiketleri (C-ShT 11 tür, C-Ave 5 tür), tür başına AUC'nin düz ortalaması

| Yöntem | C-ShT | eylem / görünüm | C-Ave | eylem / görünüm |
|---|---|---|---|---|
| AnyAnomaly, ana sürüm (Chat-UniVi-7B) | 85,7 | 83,9 / 89,0 | 90,3 | 86,5 / 95,9 |
| AnyAnomaly, Qwen2.5-VL-3B | 90,2 | – | 88,1 | – |
| AnyAnomaly, Qwen2.5-VL-7B | **95,5** | – | **92,4** | – |
| C | 79,6 | 75,6 / 86,5 | 74,4 | 62,4 / 92,4 |
| C + S4 | 83,4 | 78,2 / 92,6 | 68,2 | 53,2 / 90,8 |
| S4 | 79,2 | 74,6 / 87,4 | 63,3 | 46,3 / 88,8 |
| S0 (eğitimsiz) | 77,0 | 71,7 / 86,5 | 65,2 | 48,8 / 89,8 |
| Msd | 83,4 | 78,1 / 92,6 | 76,3 | 67,5 / 89,4 |
| R0 | 75,5 | 72,5 / 80,9 | 77,6 | 67,7 / 92,4 |

- Tür örnekleri (AnyAnomaly ana sürüm / C + S4): Avenue fırlatma 90 / 45, dans 92 / 42, koşma 78 / 72, çok yakın 92 / 82, bisiklet 100 / 100. ShanghaiTech fırlatma 91 / 60, atlama 95 / 89, kavga 98 / 85, bisiklet 78 / 92, araba 91 / 96, motosiklet 87 / 95.
- AnyAnomaly görüntüye bakar ve her uyarı türünü ayrı sorgular; hızı tek tür için RTX 3090'da ölçülmüş (7B: 24 kare/s). Xavier'de ölçülmedi.

## 3. AnomalyRuler'ın kare düzeyi ölçüsü, ShanghaiTech (doğruluk / kesinlik / yakalama / F1)

AnomalyRuler 81,8 / 90,2 / 64,3 / 75,1. Bizde C (eşik 0,39) 75,5 / 75,1 / 63,2 / 68,7; Msd 74,8 / 74,3 / 62,3 / 67,8; SC4 (0,42) 70,6 / 66,6 / 61,5 / 64,0; S4 64,7 / 59,8 / 51,6 / 55,4; R0 70,1 / 67,1 / 58,2 / 62,3.

## 4. Sonuç

1. Literatürün ölçüsünde en güçlü etiketsiz yöntemlerin gerisindeyiz.
2. SC4'ün C'ye üstünlüğü (0,792'ye 0,757) yalnız bizim olay F1'imizde ve C-ShT tür ortalamasında var. Kare AUC'de iki kümede de, C-Ave'de ve kare düzeyi F1'de karar modelini eklemek C'yi düşürüyor. Üstünlük ölçüye bağlıdır.
3. Kayıp en çok kutu izinin taşımadığı eylem türlerinde (fırlatma, dans). Nesne türlerinde geride değiliz.
4. Karar modelinin görüntü girişi var ve hiç kullanılmadı: elephant-1 kartı "Inputs: text and images", eğitim "text and image decisions"; elephant-1 ağırlığında 333 görüntü kodlayıcı tensörü, OpenChoice v2 Compact deposunda `mmproj-F16.gguf`. Denenecek ilk yol budur (sınanmadı).
