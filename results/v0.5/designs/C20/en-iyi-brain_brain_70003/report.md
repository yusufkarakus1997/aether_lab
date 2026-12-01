# Tasarım raporu — C20 — en-iyi-brain (brain, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `brain` · kontrolcü: sinir ağı 14-12-2 · koşu: brain/C20/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.6 |
| chassis_width | 0.4 |
| wheelbase | 0.4 |
| track | 0.52 |
| wheel_diameter | 0.2 |
| wheel_width | 0.06 |
| sensor_height | 0.15 |
| sensor_range | 4 |
| sensor_fov | 120 |
| battery_wh | 150 |
| gear_ratio | 30 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.600 × 0.580 m |
| yerden yükseklik | 60 mm |

## Kütle dağılımı

- Toplam kütle **11.19 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -3.2, y = 0.0, z = 7.9 mm; yerden 108 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.3562, Iyy = 0.3965, Izz = 0.7002, Ixy = 0.00e+00, Ixz = -1.32e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 54.0 N, arka 55.8 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 62.0°, geri 61.3°, yanal 69.6°/69.6°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 5.83 N·m (sürücü akım sınırı 8 A), boşta hız 26.7 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.59 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 5.83 N·m (kapasitenin %100'i), en büyük RMS tork 3.09 N·m, tepe motor elektrik gücü 181 W, ısıl durum en çok 0.10 (1 = sürekli sınır), tepe batarya akımı 20.3 A (sınır 18.7 A).

## Batarya enerji gereksinimi

- Kapasite 150 Wh = 540 kJ; sabit yük 5.3 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.199 Wh (kapasitenin %0.13'i); başarılı parkur ortalaması 0.168 Wh; ilerleme başına 102 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 4.2 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 1.00 | 1.00 | 4.0 | 102 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 4.7 | 65 | 0.00 | 0.00 | 0.0 | — |
| B | 0.80 | 0.80 | 4.5 | 173 | 0.00 | 0.20 | 2.3 | — |
| C0 | 1.00 | 1.00 | 3.4 | 64 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.5 | 79 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 4.2 | 104 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 6.8 | 196 | 0.00 | 0.00 | 0.0 | — |
| D | 0.10 | 0.10 | 8.7 | 591 | 0.00 | 0.90 | 11.4 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 104 |
| kütle+20% | 1.00 | 1.00 | 127 |
| kütle−20% | 1.00 | 1.00 | 84 |
| sürtünme×0.7 | 1.00 | 1.00 | 107 |
| sürtünme×1.3 | 1.00 | 1.00 | 116 |
| verim×0.85 | 1.00 | 1.00 | 124 |
| gürültü×3 | 1.00 | 1.00 | 104 |
| gecikme 40 ms | 1.00 | 1.00 | 105 |
| gecikme 100 ms | 1.00 | 1.00 | 104 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
