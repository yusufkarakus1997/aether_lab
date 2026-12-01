# Tasarım raporu — B — en-iyi-random (random, koşu 70005)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/B/70005

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.6839 |
| chassis_width | 0.3893 |
| wheelbase | 0.6131 |
| track | 0.7067 |
| wheel_diameter | 0.2936 |
| wheel_width | 0.04719 |
| sensor_height | 0.1779 |
| sensor_range | 4.19 |
| sensor_fov | 241.9 |
| battery_wh | 89.98 |
| gear_ratio | 6.255 |
| motor | M4-güçlü |
| dış uzunluk × genişlik | 0.907 × 0.754 m |
| yerden yükseklik | 107 mm |

## Kütle dağılımı

- Toplam kütle **16.69 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -8.3, y = 0.0, z = 6.9 mm; yerden 154 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.9262, Iyy = 1.3062, Izz = 2.1205, Ixy = 0.00e+00, Ixz = -1.16e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 79.7 N, arka 84.1 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 64.0°, geri 62.7°, yanal 67.8°/67.8°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 8.44 N·m (sürücü akım sınırı 25 A), boşta hız 63.9 rad/s, motor en büyük mekanik güç 412 W (akım sınırıyla; teorik V²/4R = 480 W), sürekli akım 10.0 A.
- Düz zemin en büyük hız (analitik) 9.23 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 7.08 N·m (kapasitenin %84'i), en büyük RMS tork 5.53 N·m, tepe motor elektrik gücü 148 W, ısıl durum en çok 0.23 (1 = sürekli sınır), tepe batarya akımı 12.7 A (sınır 11.2 A).

## Batarya enerji gereksinimi

- Kapasite 90 Wh = 324 kJ; sabit yük 5.8 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.492 Wh (kapasitenin %0.55'i); başarılı parkur ortalaması 0.160 Wh; ilerleme başına 535 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 0.30 | 0.30 | 8.2 | 535 | 0.00 | 0.50 | 0.0 | sayısal anomali |
| A | 0.70 | 0.70 | 14.7 | 339 | 0.00 | 0.30 | 0.0 | — |
| B | 0.40 | 0.40 | 8.8 | 517 | 0.00 | 0.50 | 0.0 | sayısal anomali |
| C0 | 0.90 | 0.90 | 9.8 | 312 | 0.00 | 0.10 | 0.0 | — |
| C10 | 0.90 | 0.90 | 10.3 | 288 | 0.00 | 0.10 | 0.0 | — |
| C20 | 0.30 | 0.30 | 14.9 | 665 | 0.00 | 0.70 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 1464 | 0.00 | 0.90 | 0.0 | — |
| D | 0.00 | 0.00 | — | 3233 | 0.00 | 1.00 | 48.9 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.40 | 0.40 | 517 |
| kütle+20% | 0.10 | 0.10 | 741 |
| kütle−20% | 0.60 | 0.60 | 325 |
| sürtünme×0.7 | 0.70 | 0.70 | 233 |
| sürtünme×1.3 | 0.10 | 0.10 | 782 |
| verim×0.85 | 0.20 | 0.20 | 674 |
| gürültü×3 | 0.40 | 0.40 | 517 |
| gecikme 40 ms | 0.40 | 0.40 | 516 |
| gecikme 100 ms | 0.40 | 0.40 | 500 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
