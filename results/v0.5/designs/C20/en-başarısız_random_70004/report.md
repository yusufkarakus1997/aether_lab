# Tasarım raporu — C20 — en-başarısız (random, koşu 70004)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/C20/70004

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7899 |
| chassis_width | 0.5797 |
| wheelbase | 0.37 |
| track | 1.072 |
| wheel_diameter | 0.1605 |
| wheel_width | 0.1216 |
| sensor_height | 0.01901 |
| sensor_range | 1.001 |
| sensor_fov | 127.2 |
| battery_wh | 34.36 |
| gear_ratio | 4.76 |
| motor | M4-güçlü |
| dış uzunluk × genişlik | 0.790 × 1.193 m |
| yerden yükseklik | 40 mm |

## Kütle dağılımı

- Toplam kütle **17.10 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 8.2, y = 0.0, z = 4.0 mm; yerden 84 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.7566, Iyy = 0.7393, Izz = 2.4513, Ixy = 0.00e+00, Ixz = 1.51e-04, Iyz = 0.00e+00.
- Statik aks yükleri: ön 87.6 N, arka 80.2 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 64.5°, geri 66.4°, yanal 82.0°/82.0°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 6.43 N·m (sürücü akım sınırı 25 A), boşta hız 84.0 rad/s, motor en büyük mekanik güç 412 W (akım sınırıyla; teorik V²/4R = 480 W), sürekli akım 10.0 A.
- Düz zemin en büyük hız (analitik) 6.60 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 3.36 N·m (kapasitenin %52'i), en büyük RMS tork 2.35 N·m, tepe motor elektrik gücü 61 W, ısıl durum en çok 0.10 (1 = sürekli sınır), tepe batarya akımı 5.9 A (sınır 4.3 A).

## Batarya enerji gereksinimi

- Kapasite 34 Wh = 124 kJ; sabit yük 4.9 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.425 Wh (kapasitenin %1.24'i); başarılı parkur ortalaması — Wh; ilerleme başına 631 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.2 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 0.00 | 0.00 | — | 631 | 0.00 | 1.00 | 0.0 | — |
| A | 0.00 | 0.00 | — | 146 | 0.00 | 1.00 | 0.0 | — |
| B | 0.00 | 0.00 | — | 617 | 0.00 | 1.00 | 2.3 | — |
| C0 | 0.10 | 0.10 | 4.6 | 139 | 0.00 | 0.90 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 362 | 0.00 | 1.00 | 0.0 | — |
| C20 | 0.00 | 0.00 | — | 507 | 0.00 | 1.00 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 22407 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 9045 | 0.00 | 0.00 | 0.0 | sayısal anomali |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 507 |
| kütle+20% | 0.00 | 0.00 | 1229 |
| kütle−20% | 0.00 | 0.00 | 417 |
| sürtünme×0.7 | 0.00 | 0.00 | 707 |
| sürtünme×1.3 | 0.00 | 0.00 | 1074 |
| verim×0.85 | 0.00 | 0.00 | 1000 |
| gürültü×3 | 0.00 | 0.00 | 507 |
| gecikme 40 ms | 0.00 | 0.00 | 504 |
| gecikme 100 ms | 0.00 | 0.00 | 509 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
