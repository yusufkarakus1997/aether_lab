# Tasarım raporu — A — pareto-5 (coevo_classic, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo_classic` · kontrolcü: klasik (evrimleşmiş parametreler) · koşu: coevo_classic/A/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.5102 |
| chassis_width | 0.4985 |
| wheelbase | 0.2322 |
| track | 0.948 |
| wheel_diameter | 0.1994 |
| wheel_width | 0.03994 |
| sensor_height | 0.05353 |
| sensor_range | 7.724 |
| sensor_fov | 263.4 |
| battery_wh | 144.8 |
| gear_ratio | 27.06 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.510 × 0.988 m |
| yerden yükseklik | 60 mm |

## Kütle dağılımı

- Toplam kütle **10.26 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -2.2, y = 0.0, z = 8.0 mm; yerden 108 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.6873, Iyy = 0.1946, Izz = 0.8432, Ixy = 0.00e+00, Ixz = -7.13e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 49.4 N, arka 51.3 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 47.7°, geri 46.6°, yanal 77.7°/77.7°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 5.26 N·m (sürücü akım sınırı 8 A), boşta hız 29.6 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.86 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 5.26 N·m (kapasitenin %100'i), en büyük RMS tork 1.69 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 20.5 A (sınır 18.1 A).

## Batarya enerji gereksinimi

- Kapasite 145 Wh = 521 kJ; sabit yük 6.3 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.098 Wh (kapasitenin %0.07'i); başarılı parkur ortalaması 0.076 Wh; ilerleme başına 37 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 11.3 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.1 | 37 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.3 | 37 | 0.00 | 0.00 | 0.0 | — |
| B | 0.10 | 0.60 | 3.0 | 351 | 0.00 | 0.30 | 3.7 | hız sınırı, sayısal anomali |
| C0 | 1.00 | 1.00 | 2.5 | 40 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.7 | 60 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.1 | 89 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.2 | 146 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2086 | 0.10 | 0.70 | 22.9 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 37 |
| kütle+20% | 1.00 | 1.00 | 42 |
| kütle−20% | 0.30 | 1.00 | 34 |
| sürtünme×0.7 | 1.00 | 1.00 | 37 |
| sürtünme×1.3 | 1.00 | 1.00 | 41 |
| verim×0.85 | 1.00 | 1.00 | 42 |
| gürültü×3 | 1.00 | 1.00 | 37 |
| gecikme 40 ms | 1.00 | 1.00 | 40 |
| gecikme 100 ms | 1.00 | 1.00 | 70 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
