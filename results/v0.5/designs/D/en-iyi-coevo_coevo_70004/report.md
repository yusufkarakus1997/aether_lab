# Tasarım raporu — D — en-iyi-coevo (coevo, koşu 70004)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo` · kontrolcü: sinir ağı 14-12-2 · koşu: coevo/D/70004

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.9193 |
| chassis_width | 0.4249 |
| wheelbase | 0.5266 |
| track | 0.5596 |
| wheel_diameter | 0.2807 |
| wheel_width | 0.1048 |
| sensor_height | 0.08049 |
| sensor_range | 4.724 |
| sensor_fov | 85.13 |
| battery_wh | 156.4 |
| gear_ratio | 53.34 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.919 × 0.664 m |
| yerden yükseklik | 100 mm |

## Kütle dağılımı

- Toplam kütle **24.26 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 5.5, y = 0.0, z = 2.9 mm; yerden 143 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.2089, Iyy = 1.7062, Izz = 2.7666, Ixy = 0.00e+00, Ixz = -3.31e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 121.5 N, arka 116.5 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 60.9°, geri 61.9°, yanal 66.7°/66.7°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 34.99 N·m (sürücü akım sınırı 18 A), boşta hız 9.0 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 1.26 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 34.99 N·m (kapasitenin %100'i), en büyük RMS tork 13.26 N·m, tepe motor elektrik gücü 334 W, ısıl durum en çok 0.08 (1 = sürekli sınır), tepe batarya akımı 31.8 A (sınır 19.6 A).

## Batarya enerji gereksinimi

- Kapasite 156 Wh = 563 kJ; sabit yük 5.2 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.730 Wh (kapasitenin %0.47'i); başarılı parkur ortalaması 0.508 Wh; ilerleme başına 423 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 1.1 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 0.55 | 0.55 | 21.0 | 423 | 0.00 | 0.45 | 43.5 | — |
| A | 0.00 | 0.00 | — | 235 | 0.00 | 0.60 | 0.0 | — |
| B | 0.40 | 0.40 | 13.3 | 275 | 0.00 | 0.60 | 0.0 | — |
| C0 | 0.00 | 0.00 | — | 458 | 0.00 | 1.00 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 458 | 0.00 | 1.00 | 0.0 | — |
| C20 | 0.60 | 0.60 | 13.8 | 321 | 0.00 | 0.40 | 0.0 | — |
| C30 | 0.50 | 0.50 | 15.2 | 391 | 0.00 | 0.30 | 0.0 | — |
| D | 0.30 | 0.30 | 20.4 | 696 | 0.00 | 0.70 | 46.2 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.30 | 0.30 | 696 |
| kütle+20% | 0.20 | 0.20 | 992 |
| kütle−20% | 0.40 | 0.40 | 453 |
| sürtünme×0.7 | 0.20 | 0.20 | 604 |
| sürtünme×1.3 | 0.40 | 0.40 | 586 |
| verim×0.85 | 0.30 | 0.30 | 772 |
| gürültü×3 | 0.40 | 0.40 | 546 |
| gecikme 40 ms | 0.40 | 0.40 | 553 |
| gecikme 100 ms | 0.30 | 0.30 | 670 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
