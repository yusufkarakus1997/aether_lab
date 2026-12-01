# Tasarım raporu — C20 — en-iyi-coevo_classic (coevo_classic, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo_classic` · kontrolcü: klasik (evrimleşmiş parametreler) · koşu: coevo_classic/C20/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.4154 |
| chassis_width | 0.4336 |
| wheelbase | 0.1985 |
| track | 0.9606 |
| wheel_diameter | 0.1625 |
| wheel_width | 0.031 |
| sensor_height | 0.08047 |
| sensor_range | 7.584 |
| sensor_fov | 259.5 |
| battery_wh | 95.73 |
| gear_ratio | 21 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.415 × 0.992 m |
| yerden yükseklik | 41 mm |

## Kütle dağılımı

- Toplam kütle **7.87 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -7.4, y = 0.0, z = 12.2 mm; yerden 93 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.3838, Iyy = 0.1097, Izz = 0.4618, Ixy = 0.00e+00, Ixz = -7.63e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 35.7 N, arka 41.5 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 48.8°, geri 44.5°, yanal 79.3°/79.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 4.08 N·m (sürücü akım sınırı 8 A), boşta hız 38.1 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.99 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 4.08 N·m (kapasitenin %100'i), en büyük RMS tork 1.44 N·m, tepe motor elektrik gücü 185 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 16.5 A (sınır 12.0 A).

## Batarya enerji gereksinimi

- Kapasite 96 Wh = 345 kJ; sabit yük 6.2 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.122 Wh (kapasitenin %0.13'i); başarılı parkur ortalaması 0.107 Wh; ilerleme başına 65 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 4.2 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 1.00 | 1.00 | 2.7 | 65 | 0.00 | 0.00 | 0.0 | — |
| A | 0.00 | 1.00 | 3.1 | 29 | 0.00 | 0.00 | 0.0 | hız sınırı |
| B | 0.00 | 0.70 | 3.1 | 350 | 0.00 | 0.30 | 2.7 | hız sınırı |
| C0 | 0.00 | 1.00 | 2.3 | 32 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C10 | 0.00 | 1.00 | 2.4 | 47 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C20 | 1.00 | 1.00 | 2.7 | 65 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 3.7 | 114 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2531 | 0.10 | 0.70 | 17.9 | hız sınırı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 65 |
| kütle+20% | 1.00 | 1.00 | 75 |
| kütle−20% | 0.60 | 1.00 | 55 |
| sürtünme×0.7 | 1.00 | 1.00 | 74 |
| sürtünme×1.3 | 1.00 | 1.00 | 63 |
| verim×0.85 | 1.00 | 1.00 | 75 |
| gürültü×3 | 1.00 | 1.00 | 65 |
| gecikme 40 ms | 1.00 | 1.00 | 66 |
| gecikme 100 ms | 1.00 | 1.00 | 68 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
