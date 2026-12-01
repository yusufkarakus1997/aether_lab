# Tasarım raporu — C20 — en-iyi-coevo (coevo, koşu 70004)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo` · kontrolcü: sinir ağı 14-12-2 · koşu: coevo/C20/70004

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.477 |
| chassis_width | 0.4082 |
| wheelbase | 0.3122 |
| track | 0.7126 |
| wheel_diameter | 0.1861 |
| wheel_width | 0.07924 |
| sensor_height | 0.2881 |
| sensor_range | 5.785 |
| sensor_fov | 225.7 |
| battery_wh | 94.34 |
| gear_ratio | 13.5 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.498 × 0.792 m |
| yerden yükseklik | 53 mm |

## Kütle dağılımı

- Toplam kütle **12.90 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 7.6, y = 0.0, z = 12.1 mm; yerden 105 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.6818, Iyy = 0.3448, Izz = 0.9264, Ixy = 0.00e+00, Ixz = -1.51e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 66.3 N, arka 60.2 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 54.7°, geri 57.3°, yanal 75.1°/75.1°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 9.84 N·m (sürücü akım sınırı 18 A), boşta hız 35.6 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 3.28 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 8.65 N·m (kapasitenin %88'i), en büyük RMS tork 3.33 N·m, tepe motor elektrik gücü 173 W, ısıl durum en çok 0.02 (1 = sürekli sınır), tepe batarya akımı 16.2 A (sınır 11.8 A).

## Batarya enerji gereksinimi

- Kapasite 94 Wh = 340 kJ; sabit yük 5.9 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.185 Wh (kapasitenin %0.20'i); başarılı parkur ortalaması 0.159 Wh; ilerleme başına 97 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 2.8 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 1.00 | 1.00 | 3.1 | 97 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 4.2 | 57 | 0.00 | 0.00 | 0.0 | — |
| B | 0.60 | 0.60 | 3.6 | 558 | 0.00 | 0.40 | 14.2 | — |
| C0 | 1.00 | 1.00 | 3.1 | 61 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.9 | 73 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.1 | 96 | 0.00 | 0.00 | 0.0 | — |
| C30 | 0.90 | 1.00 | 4.6 | 165 | 0.00 | 0.00 | 0.0 | hız sınırı |
| D | 0.00 | 0.00 | — | 2719 | 0.30 | 0.60 | 48.3 | hız sınırı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 96 |
| kütle+20% | 1.00 | 1.00 | 113 |
| kütle−20% | 1.00 | 1.00 | 81 |
| sürtünme×0.7 | 0.90 | 0.90 | 152 |
| sürtünme×1.3 | 1.00 | 1.00 | 99 |
| verim×0.85 | 1.00 | 1.00 | 112 |
| gürültü×3 | 1.00 | 1.00 | 96 |
| gecikme 40 ms | 1.00 | 1.00 | 98 |
| gecikme 100 ms | 1.00 | 1.00 | 101 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
