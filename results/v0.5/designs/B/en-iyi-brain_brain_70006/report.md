# Tasarım raporu — B — en-iyi-brain (brain, koşu 70006)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `brain` · kontrolcü: sinir ağı 14-12-2 · koşu: brain/B/70006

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
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 5.67 N·m (kapasitenin %97'i), en büyük RMS tork 3.89 N·m, tepe motor elektrik gücü 121 W, ısıl durum en çok 0.30 (1 = sürekli sınır), tepe batarya akımı 11.4 A (sınır 18.7 A).

## Batarya enerji gereksinimi

- Kapasite 150 Wh = 540 kJ; sabit yük 5.3 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.297 Wh (kapasitenin %0.20'i); başarılı parkur ortalaması 0.114 Wh; ilerleme başına 287 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 1.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 0.25 | 0.25 | 11.1 | 287 | 0.00 | 0.75 | 5.2 | — |
| A | 1.00 | 1.00 | 10.4 | 80 | 0.00 | 0.00 | 0.0 | — |
| B | 0.30 | 0.30 | 11.6 | 263 | 0.00 | 0.70 | 6.3 | — |
| C0 | 1.00 | 1.00 | 8.1 | 70 | 0.00 | 0.00 | 0.0 | — |
| C10 | 0.90 | 0.90 | 8.8 | 102 | 0.00 | 0.10 | 0.0 | — |
| C20 | 0.60 | 0.60 | 9.6 | 202 | 0.00 | 0.40 | 0.0 | — |
| C30 | 0.10 | 0.10 | 16.4 | 424 | 0.00 | 0.90 | 0.0 | — |
| D | 0.10 | 0.10 | 14.3 | 875 | 0.00 | 0.90 | 14.5 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.30 | 0.30 | 263 |
| kütle+20% | 0.20 | 0.20 | 342 |
| kütle−20% | 0.40 | 0.40 | 221 |
| sürtünme×0.7 | 0.50 | 0.50 | 168 |
| sürtünme×1.3 | 0.20 | 0.20 | 418 |
| verim×0.85 | 0.20 | 0.20 | 307 |
| gürültü×3 | 0.30 | 0.30 | 262 |
| gecikme 40 ms | 0.20 | 0.20 | 298 |
| gecikme 100 ms | 0.30 | 0.30 | 258 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
