# Tasarım raporu — A — en-başarısız-optimize (brain, koşu 70007)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `brain` · kontrolcü: sinir ağı 14-12-2 · koşu: brain/A/70007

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
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 5.83 N·m (kapasitenin %100'i), en büyük RMS tork 2.02 N·m, tepe motor elektrik gücü 154 W, ısıl durum en çok 0.05 (1 = sürekli sınır), tepe batarya akımı 19.1 A (sınır 18.7 A).

## Batarya enerji gereksinimi

- Kapasite 150 Wh = 540 kJ; sabit yük 5.3 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.194 Wh (kapasitenin %0.13'i); başarılı parkur ortalaması 0.132 Wh; ilerleme başına 281 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 1.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 0.35 | 0.35 | 4.7 | 281 | 0.00 | 0.65 | 0.0 | — |
| A | 0.10 | 0.10 | 5.1 | 456 | 0.00 | 0.90 | 0.0 | — |
| B | 0.30 | 0.30 | 5.3 | 726 | 0.00 | 0.70 | 12.8 | — |
| C0 | 0.60 | 0.60 | 3.9 | 269 | 0.00 | 0.40 | 0.0 | — |
| C10 | 0.70 | 0.70 | 4.2 | 202 | 0.00 | 0.30 | 0.0 | — |
| C20 | 0.50 | 0.50 | 7.1 | 323 | 0.00 | 0.50 | 0.0 | — |
| C30 | 0.10 | 0.10 | 8.9 | 803 | 0.00 | 0.90 | 0.0 | hız sınırı |
| D | 0.00 | 0.00 | — | 2890 | 0.00 | 1.00 | 97.8 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.10 | 0.10 | 456 |
| kütle+20% | 0.10 | 0.10 | 526 |
| kütle−20% | 0.30 | 0.30 | 292 |
| sürtünme×0.7 | 0.40 | 0.40 | 245 |
| sürtünme×1.3 | 0.10 | 0.10 | 561 |
| verim×0.85 | 0.10 | 0.10 | 516 |
| gürültü×3 | 0.10 | 0.10 | 456 |
| gecikme 40 ms | 0.10 | 0.10 | 451 |
| gecikme 100 ms | 0.10 | 0.10 | 446 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
