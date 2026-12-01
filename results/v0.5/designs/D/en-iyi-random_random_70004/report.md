# Tasarım raporu — D — en-iyi-random (random, koşu 70004)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/D/70004

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.9498 |
| chassis_width | 0.329 |
| wheelbase | 0.785 |
| track | 0.4073 |
| wheel_diameter | 0.383 |
| wheel_width | 0.0445 |
| sensor_height | 0.1099 |
| sensor_range | 1.919 |
| sensor_fov | 63.95 |
| battery_wh | 236.6 |
| gear_ratio | 14.68 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 1.168 × 0.452 m |
| yerden yükseklik | 151 mm |

## Kütle dağılımı

- Toplam kütle **20.74 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -5.3, y = 0.0, z = 2.9 mm; yerden 194 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.5880, Iyy = 2.6816, Izz = 3.0691, Ixy = 0.00e+00, Ixz = -1.07e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 100.4 N, arka 103.1 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 64.0°, geri 63.3°, yanal 49.3°/49.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 10.70 N·m (sürücü akım sınırı 18 A), boşta hız 32.7 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 6.21 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 10.18 N·m (kapasitenin %95'i), en büyük RMS tork 8.51 N·m, tepe motor elektrik gücü 160 W, ısıl durum en çok 0.52 (1 = sürekli sınır), tepe batarya akımı 13.4 A (sınır 29.6 A).

## Batarya enerji gereksinimi

- Kapasite 237 Wh = 852 kJ; sabit yük 4.8 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 1.189 Wh (kapasitenin %0.50'i); başarılı parkur ortalaması 0.866 Wh; ilerleme başına 2731 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.2 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 0.05 | 0.05 | 24.5 | 2731 | 0.00 | 0.95 | 36.0 | — |
| A | 0.00 | 0.00 | — | 142 | 0.00 | 0.40 | 0.0 | — |
| B | 0.10 | 0.10 | 21.4 | 167 | 0.00 | 0.90 | 0.0 | — |
| C0 | 0.00 | 0.00 | — | 95 | 0.00 | 1.00 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 6149 | 0.00 | 1.00 | 0.0 | — |
| C20 | 0.00 | 0.00 | — | 2401 | 0.00 | 1.00 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 2410 | 0.00 | 1.00 | 0.0 | — |
| D | 0.10 | 0.10 | 24.5 | 2567 | 0.00 | 0.90 | 45.8 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.10 | 0.10 | 2567 |
| kütle+20% | 0.00 | 0.00 | 3256 |
| kütle−20% | 0.10 | 0.10 | 1843 |
| sürtünme×0.7 | 0.20 | 0.20 | 1278 |
| sürtünme×1.3 | 0.00 | 0.00 | 3390 |
| verim×0.85 | 0.00 | 0.00 | 3218 |
| gürültü×3 | 0.10 | 0.10 | 2566 |
| gecikme 40 ms | 0.10 | 0.10 | 2560 |
| gecikme 100 ms | 0.10 | 0.10 | 2558 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
