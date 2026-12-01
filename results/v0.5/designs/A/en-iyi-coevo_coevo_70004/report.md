# Tasarım raporu — A — en-iyi-coevo (coevo, koşu 70004)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo` · kontrolcü: sinir ağı 14-12-2 · koşu: coevo/A/70004

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.4324 |
| chassis_width | 0.3767 |
| wheelbase | 0.1559 |
| track | 0.5545 |
| wheel_diameter | 0.1393 |
| wheel_width | 0.04791 |
| sensor_height | 0.2329 |
| sensor_range | 4.998 |
| sensor_fov | 143.8 |
| battery_wh | 24.43 |
| gear_ratio | 6.304 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.432 × 0.602 m |
| yerden yükseklik | 30 mm |

## Kütle dağılımı

- Toplam kütle **8.58 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 6.9, y = 0.0, z = 15.0 mm; yerden 85 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.2273, Iyy = 0.1113, Izz = 0.2835, Ixy = 0.00e+00, Ixz = -6.78e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 45.8 N, arka 38.4 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 40.0°, geri 45.1°, yanal 74.3°/74.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 5.11 N·m (sürücü akım sınırı 18 A), boşta hız 76.1 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 5.22 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 2.27 N·m (kapasitenin %45'i), en büyük RMS tork 0.75 N·m, tepe motor elektrik gücü 45 W, ısıl durum en çok 0.00 (1 = sürekli sınır), tepe batarya akımı 3.6 A (sınır 3.1 A).

## Batarya enerji gereksinimi

- Kapasite 24 Wh = 88 kJ; sabit yük 5.5 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.059 Wh (kapasitenin %0.24'i); başarılı parkur ortalaması 0.050 Wh; ilerleme başına 24 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 2.9 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.4 | 24 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.6 | 25 | 0.00 | 0.00 | 0.0 | — |
| B | 0.20 | 0.20 | 3.3 | 329 | 0.00 | 0.80 | 3.1 | batarya akımı |
| C0 | 1.00 | 1.00 | 2.7 | 25 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 4.1 | 35 | 0.00 | 0.00 | 0.0 | — |
| C20 | 0.60 | 0.60 | 7.5 | 83 | 0.00 | 0.40 | 0.0 | — |
| C30 | 0.10 | 0.10 | 17.0 | 372 | 0.00 | 0.90 | 0.0 | — |
| D | 0.00 | 0.00 | — | 1994 | 0.00 | 1.00 | 24.8 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 25 |
| kütle+20% | 1.00 | 1.00 | 28 |
| kütle−20% | 0.90 | 1.00 | 21 |
| sürtünme×0.7 | 1.00 | 1.00 | 21 |
| sürtünme×1.3 | 1.00 | 1.00 | 28 |
| verim×0.85 | 1.00 | 1.00 | 28 |
| gürültü×3 | 1.00 | 1.00 | 25 |
| gecikme 40 ms | 1.00 | 1.00 | 25 |
| gecikme 100 ms | 1.00 | 1.00 | 25 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
