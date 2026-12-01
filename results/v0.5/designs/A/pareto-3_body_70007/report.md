# Tasarım raporu — A — pareto-3 (body, koşu 70007)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/A/70007

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.6873 |
| chassis_width | 0.4854 |
| wheelbase | 0.2069 |
| track | 0.9274 |
| wheel_diameter | 0.1933 |
| wheel_width | 0.0379 |
| sensor_height | 0.1161 |
| sensor_range | 6.9 |
| sensor_fov | 122.2 |
| battery_wh | 109.9 |
| gear_ratio | 16.6 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.687 × 0.965 m |
| yerden yükseklik | 57 mm |

## Kütle dağılımı

- Toplam kütle **12.79 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -8.2, y = 0.0, z = 7.2 mm; yerden 104 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.7028, Iyy = 0.3709, Izz = 1.0271, Ixy = 0.00e+00, Ixz = -6.96e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 57.7 N, arka 67.7 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 47.1°, geri 42.5°, yanal 77.9°/77.9°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 12.10 N·m (sürücü akım sınırı 18 A), boşta hız 28.9 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 2.78 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 12.10 N·m (kapasitenin %100'i), en büyük RMS tork 2.81 N·m, tepe motor elektrik gücü 236 W, ısıl durum en çok 0.01 (1 = sürekli sınır), tepe batarya akımı 14.7 A (sınır 13.7 A).

## Batarya enerji gereksinimi

- Kapasite 110 Wh = 396 kJ; sabit yük 5.6 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.098 Wh (kapasitenin %0.09'i); başarılı parkur ortalaması 0.068 Wh; ilerleme başına 33 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 9.6 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.3 | 33 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.5 | 34 | 0.00 | 0.00 | 0.0 | — |
| B | 0.10 | 0.70 | 3.2 | 281 | 0.00 | 0.30 | 5.7 | hız sınırı |
| C0 | 1.00 | 1.00 | 2.6 | 36 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.7 | 58 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.0 | 84 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 3.9 | 144 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2710 | 0.00 | 0.80 | 13.7 | batarya akımı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 34 |
| kütle+20% | 1.00 | 1.00 | 37 |
| kütle−20% | 1.00 | 1.00 | 31 |
| sürtünme×0.7 | 1.00 | 1.00 | 36 |
| sürtünme×1.3 | 1.00 | 1.00 | 34 |
| verim×0.85 | 1.00 | 1.00 | 39 |
| gürültü×3 | 1.00 | 1.00 | 34 |
| gecikme 40 ms | 1.00 | 1.00 | 38 |
| gecikme 100 ms | 1.00 | 1.00 | 64 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
