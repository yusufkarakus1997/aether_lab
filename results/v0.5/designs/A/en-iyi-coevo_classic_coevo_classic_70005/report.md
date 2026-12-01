# Tasarım raporu — A — en-iyi-coevo_classic (coevo_classic, koşu 70005)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo_classic` · kontrolcü: klasik (evrimleşmiş parametreler) · koşu: coevo_classic/A/70005

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.6444 |
| chassis_width | 0.3019 |
| wheelbase | 0.2632 |
| track | 0.9318 |
| wheel_diameter | 0.1418 |
| wheel_width | 0.03365 |
| sensor_height | 0.07961 |
| sensor_range | 1.701 |
| sensor_fov | 168.5 |
| battery_wh | 45.76 |
| gear_ratio | 27.75 |
| motor | M1-küçük |
| dış uzunluk × genişlik | 0.644 × 0.965 m |
| yerden yükseklik | 31 mm |

## Kütle dağılımı

- Toplam kütle **6.62 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -4.0, y = 0.0, z = 12.4 mm; yerden 83 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.2617, Iyy = 0.1963, Izz = 0.4327, Ixy = 0.00e+00, Ixz = -6.54e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 31.5 N, arka 33.4 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 58.5°, geri 56.9°, yanal 80.2°/80.2°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 1.48 N·m (sürücü akım sınırı 3 A), boşta hız 39.3 rad/s, motor en büyük mekanik güç 18 W (akım sınırıyla; teorik V²/4R = 18 W), sürekli akım 0.8 A.
- Düz zemin en büyük hız (analitik) 2.53 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 1.38 N·m (kapasitenin %93'i), en büyük RMS tork 0.49 N·m, tepe motor elektrik gücü 63 W, ısıl durum en çok 0.05 (1 = sürekli sınır), tepe batarya akımı 6.5 A (sınır 5.7 A).

## Batarya enerji gereksinimi

- Kapasite 46 Wh = 165 kJ; sabit yük 5.2 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.063 Wh (kapasitenin %0.14'i); başarılı parkur ortalaması 0.051 Wh; ilerleme başına 25 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 5.3 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.7 | 25 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.9 | 25 | 0.00 | 0.00 | 0.0 | — |
| B | 0.30 | 0.30 | 3.8 | 470 | 0.00 | 0.70 | 5.2 | — |
| C0 | 1.00 | 1.00 | 2.9 | 26 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.3 | 41 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 4.4 | 67 | 0.00 | 0.00 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 349 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 1532 | 0.00 | 0.80 | 12.3 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 25 |
| kütle+20% | 1.00 | 1.00 | 29 |
| kütle−20% | 1.00 | 1.00 | 22 |
| sürtünme×0.7 | 1.00 | 1.00 | 23 |
| sürtünme×1.3 | 1.00 | 1.00 | 29 |
| verim×0.85 | 1.00 | 1.00 | 29 |
| gürültü×3 | 1.00 | 1.00 | 25 |
| gecikme 40 ms | 1.00 | 1.00 | 26 |
| gecikme 100 ms | 1.00 | 1.00 | 27 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
