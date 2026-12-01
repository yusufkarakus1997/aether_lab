# Tasarım raporu — D — en-başarısız (random, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/D/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7413 |
| chassis_width | 0.4427 |
| wheelbase | 0.5745 |
| track | 0.6071 |
| wheel_diameter | 0.4816 |
| wheel_width | 0.1133 |
| sensor_height | 0.1553 |
| sensor_range | 7.029 |
| sensor_fov | 135.3 |
| battery_wh | 422.2 |
| gear_ratio | 69.6 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 1.056 × 0.720 m |
| yerden yükseklik | 201 mm |

## Kütle dağılımı

- Toplam kütle **51.05 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -7.9, y = 0.0, z = 1.4 mm; yerden 242 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 4.2447, Iyy = 4.8619, Izz = 7.9812, Ixy = 0.00e+00, Ixz = -1.72e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 243.5 N, arka 257.3 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 50.6°, geri 49.1°, yanal 56.1°/56.1°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 45.66 N·m (sürücü akım sınırı 18 A), boşta hız 6.9 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 1.65 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 40.98 N·m (kapasitenin %90'i), en büyük RMS tork 36.86 N·m, tepe motor elektrik gücü 121 W, ısıl durum en çok 0.30 (1 = sürekli sınır), tepe batarya akımı 10.5 A (sınır 52.8 A).

## Batarya enerji gereksinimi

- Kapasite 422 Wh = 1520 kJ; sabit yük 5.7 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.880 Wh (kapasitenin %0.21'i); başarılı parkur ortalaması — Wh; ilerleme başına 3017 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.4 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 0.00 | 0.00 | — | 3017 | 0.00 | 0.90 | 32.6 | sayısal anomali |
| A | 0.00 | 0.00 | — | 280 | 0.00 | 0.30 | 0.0 | — |
| B | 0.00 | 0.00 | — | 344 | 0.00 | 0.60 | 0.0 | — |
| C0 | 0.00 | 0.00 | — | 227 | 0.00 | 0.30 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 679 | 0.00 | 0.30 | 0.0 | — |
| C20 | 0.00 | 0.00 | — | 9366 | 0.00 | 0.90 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 49018 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2122 | 0.00 | 0.90 | 39.4 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 2122 |
| kütle+20% | 0.00 | 0.00 | 3137 |
| kütle−20% | 0.00 | 0.00 | 1408 |
| sürtünme×0.7 | 0.00 | 0.00 | 1120 |
| sürtünme×1.3 | 0.00 | 0.00 | 3075 |
| verim×0.85 | 0.00 | 0.00 | 3067 |
| gürültü×3 | 0.00 | 0.00 | 2123 |
| gecikme 40 ms | 0.00 | 0.00 | 2106 |
| gecikme 100 ms | 0.00 | 0.00 | 2116 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
