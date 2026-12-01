# Tasarım raporu — A — en-başarısız (random, koşu 70000)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/A/70000

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.8193 |
| chassis_width | 0.6082 |
| wheelbase | 0.2378 |
| track | 0.7734 |
| wheel_diameter | 0.2211 |
| wheel_width | 0.1376 |
| sensor_height | 0.1368 |
| sensor_range | 3.065 |
| sensor_fov | 117.9 |
| battery_wh | 346.7 |
| gear_ratio | 18.73 |
| motor | M3-büyük |
| dış uzunluk × genişlik | 0.819 × 0.911 m |
| yerden yükseklik | 71 mm |

## Kütle dağılımı

- Toplam kütle **23.09 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 38.5, y = 0.0, z = 2.7 mm; yerden 113 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.9242, Iyy = 0.9035, Izz = 2.7258, Ixy = 0.00e+00, Ixz = 9.00e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 149.9 N, arka 76.6 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 35.4°, geri 54.3°, yanal 76.0°/76.0°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 10.24 N·m (sürücü akım sınırı 15 A), boşta hız 28.5 rad/s, motor en büyük mekanik güç 180 W (akım sınırıyla; teorik V²/4R = 180 W), sürekli akım 5.0 A.
- Düz zemin en büyük hız (analitik) 3.08 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 6.31 N·m (kapasitenin %62'i), en büyük RMS tork 2.16 N·m, tepe motor elektrik gücü 68 W, ısıl durum en çok 0.06 (1 = sürekli sınır), tepe batarya akımı 6.3 A (sınır 43.3 A).

## Batarya enerji gereksinimi

- Kapasite 347 Wh = 1248 kJ; sabit yük 5.1 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.199 Wh (kapasitenin %0.06'i); başarılı parkur ortalaması — Wh; ilerleme başına 118 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 8.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 0.00 | 0.00 | — | 118 | 0.00 | 0.10 | 0.0 | — |
| A | 0.00 | 0.00 | — | 123 | 0.00 | 0.10 | 0.0 | — |
| B | 0.00 | 0.00 | — | 346 | 0.00 | 0.90 | 0.5 | — |
| C0 | 0.00 | 0.00 | — | 140 | 0.00 | 0.20 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 443 | 0.00 | 0.40 | 0.0 | — |
| C20 | 0.00 | 0.00 | — | 28142 | 0.00 | 1.00 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 29413 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 28043 | 0.00 | 0.90 | 0.9 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 123 |
| kütle+20% | 0.00 | 0.00 | 153 |
| kütle−20% | 0.00 | 0.00 | 93 |
| sürtünme×0.7 | 0.00 | 0.00 | 82 |
| sürtünme×1.3 | 0.00 | 0.00 | 166 |
| verim×0.85 | 0.00 | 0.00 | 149 |
| gürültü×3 | 0.00 | 0.00 | 123 |
| gecikme 40 ms | 0.00 | 0.00 | 123 |
| gecikme 100 ms | 0.00 | 0.00 | 122 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
