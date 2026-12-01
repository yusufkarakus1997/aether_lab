# Tasarım raporu — D — tarım-benzeri

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `ref` · kontrolcü: klasik (sabit) · koşu: —

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 1 |
| chassis_width | 0.7 |
| wheelbase | 0.75 |
| track | 0.95 |
| wheel_diameter | 0.4 |
| wheel_width | 0.12 |
| sensor_height | 0.3 |
| sensor_range | 6 |
| sensor_fov | 180 |
| battery_wh | 500 |
| gear_ratio | 60 |
| motor | M4-güçlü |
| dış uzunluk × genişlik | 1.150 × 1.070 m |
| yerden yükseklik | 160 mm |

## Kütle dağılımı

- Toplam kütle **48.79 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -0.5, y = 0.0, z = 2.3 mm; yerden 202 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 7.4943, Iyy = 6.4069, Izz = 13.2501, Ixy = 0.00e+00, Ixz = -5.07e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 239.0 N, arka 239.6 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 61.7°, geri 61.6°, yanal 69.3°/69.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 65.61 N·m (sürücü akım sınırı 25 A), boşta hız 6.7 rad/s, motor en büyük mekanik güç 412 W (akım sınırıyla; teorik V²/4R = 480 W), sürekli akım 10.0 A.
- Düz zemin en büyük hız (analitik) 1.32 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 65.61 N·m (kapasitenin %100'i), en büyük RMS tork 65.61 N·m, tepe motor elektrik gücü 600 W, ısıl durum en çok 0.27 (1 = sürekli sınır), tepe batarya akımı 76.1 A (sınır 62.5 A).

## Batarya enerji gereksinimi

- Kapasite 500 Wh = 1800 kJ; sabit yük 5.7 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 2.467 Wh (kapasitenin %0.49'i); başarılı parkur ortalaması 2.467 Wh; ilerleme başına 13384 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.1 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 0.05 | 0.05 | 17.8 | 13384 | 0.00 | 0.05 | 7.5 | sayısal anomali |
| A | 1.00 | 1.00 | 7.3 | 259 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 6.4 | 216 | 0.00 | 0.00 | 0.0 | — |
| C0 | 1.00 | 1.00 | 5.4 | 245 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 5.8 | 298 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 6.6 | 392 | 0.00 | 0.00 | 0.0 | — |
| C30 | 0.90 | 0.90 | 7.6 | 645 | 0.00 | 0.10 | 0.0 | — |
| D | 0.00 | 0.00 | — | 83476 | 0.00 | 0.10 | 6.4 | sayısal anomali |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 83476 |
| kütle+20% | 0.00 | 0.00 | 83400 |
| kütle−20% | 0.00 | 0.00 | 85047 |
| sürtünme×0.7 | 0.00 | 0.00 | 13920 |
| sürtünme×1.3 | 0.00 | 0.00 | 87408 |
| verim×0.85 | 0.00 | 0.00 | 83553 |
| gürültü×3 | 0.00 | 0.00 | 83476 |
| gecikme 40 ms | 0.00 | 0.00 | 11594 |
| gecikme 100 ms | 0.00 | 0.00 | 12589 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
