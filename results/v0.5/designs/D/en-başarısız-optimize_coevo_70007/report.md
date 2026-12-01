# Tasarım raporu — D — en-başarısız-optimize (coevo, koşu 70007)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo` · kontrolcü: sinir ağı 14-12-2 · koşu: coevo/D/70007

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.5291 |
| chassis_width | 0.7981 |
| wheelbase | 0.2561 |
| track | 0.9183 |
| wheel_diameter | 0.1994 |
| wheel_width | 0.07265 |
| sensor_height | 0.3808 |
| sensor_range | 3.894 |
| sensor_fov | 41.26 |
| battery_wh | 71.76 |
| gear_ratio | 26.92 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.529 × 0.991 m |
| yerden yükseklik | 60 mm |

## Kütle dağılımı

- Toplam kütle **15.66 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -3.9, y = 0.0, z = 8.8 mm; yerden 109 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.7156, Iyy = 0.3932, Izz = 1.9986, Ixy = 0.00e+00, Ixz = -1.35e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 74.5 N, arka 79.1 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 50.6°, geri 48.8°, yanal 77.6°/77.6°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 19.63 N·m (sürücü akım sınırı 18 A), boşta hız 17.8 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 1.77 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 19.63 N·m (kapasitenin %100'i), en büyük RMS tork 11.25 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.09 (1 = sürekli sınır), tepe batarya akımı 16.8 A (sınır 9.0 A).

## Batarya enerji gereksinimi

- Kapasite 72 Wh = 258 kJ; sabit yük 4.9 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.405 Wh (kapasitenin %0.56'i); başarılı parkur ortalaması — Wh; ilerleme başına 1392 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.1 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 0.00 | 0.00 | — | 1392 | 0.00 | 0.65 | 33.8 | — |
| A | 0.10 | 0.10 | 18.1 | 105 | 0.00 | 0.80 | 0.0 | — |
| B | 0.10 | 0.10 | 8.9 | 671 | 0.00 | 0.90 | 14.8 | — |
| C0 | 0.20 | 0.20 | 6.6 | 201 | 0.00 | 0.80 | 0.0 | — |
| C10 | 0.20 | 0.20 | 6.7 | 190 | 0.00 | 0.80 | 0.0 | — |
| C20 | 0.20 | 0.20 | 7.3 | 201 | 0.00 | 0.80 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 598 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 1281 | 0.00 | 0.80 | 44.6 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 1281 |
| kütle+20% | 0.00 | 0.00 | 1330 |
| kütle−20% | 0.00 | 0.00 | 922 |
| sürtünme×0.7 | 0.00 | 0.00 | 956 |
| sürtünme×1.3 | 0.00 | 0.00 | 1288 |
| verim×0.85 | 0.00 | 0.00 | 1258 |
| gürültü×3 | 0.00 | 0.00 | 1364 |
| gecikme 40 ms | 0.00 | 0.00 | 1060 |
| gecikme 100 ms | 0.00 | 0.00 | 1342 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
