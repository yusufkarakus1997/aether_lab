# Tasarım raporu — B — en-başarısız (random, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `random` · kontrolcü: sinir ağı 14-12-2 · koşu: random/B/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.5755 |
| chassis_width | 0.4748 |
| wheelbase | 0.3362 |
| track | 0.7498 |
| wheel_diameter | 0.2767 |
| wheel_width | 0.08132 |
| sensor_height | 0.1913 |
| sensor_range | 5.63 |
| sensor_fov | 104.7 |
| battery_wh | 42.75 |
| gear_ratio | 17.88 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.613 × 0.831 m |
| yerden yükseklik | 98 mm |

## Kütle dağılımı

- Toplam kütle **18.31 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 2.2, y = 0.0, z = 6.1 mm; yerden 144 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.5238, Iyy = 0.6043, Izz = 1.9971, Ixy = 0.00e+00, Ixz = -6.10e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 91.0 N, arka 88.6 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 48.9°, geri 49.7°, yanal 70.8°/70.8°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 13.03 N·m (sürücü akım sınırı 18 A), boşta hız 26.8 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 3.69 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 6.67 N·m (kapasitenin %51'i), en büyük RMS tork 3.37 N·m, tepe motor elektrik gücü 45 W, ısıl durum en çok 0.08 (1 = sürekli sınır), tepe batarya akımı 4.3 A (sınır 5.3 A).

## Batarya enerji gereksinimi

- Kapasite 43 Wh = 154 kJ; sabit yük 5.4 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.229 Wh (kapasitenin %0.54'i); başarılı parkur ortalaması — Wh; ilerleme başına 131 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 0.9 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 0.00 | 0.00 | — | 131 | 0.00 | 0.75 | 0.0 | — |
| A | 0.00 | 0.00 | — | 74 | 0.00 | 0.30 | 0.0 | — |
| B | 0.00 | 0.00 | — | 115 | 0.00 | 0.70 | 0.0 | — |
| C0 | 0.00 | 0.00 | — | 101 | 0.00 | 0.50 | 0.0 | — |
| C10 | 0.00 | 0.00 | — | 178 | 0.00 | 0.20 | 0.0 | — |
| C20 | 0.00 | 0.00 | — | 578 | 0.00 | 0.80 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 16410 | 0.00 | 1.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2156 | 0.00 | 1.00 | 1.0 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.00 | 0.00 | 115 |
| kütle+20% | 0.00 | 0.00 | 137 |
| kütle−20% | 0.00 | 0.00 | 97 |
| sürtünme×0.7 | 0.00 | 0.00 | 141 |
| sürtünme×1.3 | 0.00 | 0.00 | 149 |
| verim×0.85 | 0.00 | 0.00 | 136 |
| gürültü×3 | 0.00 | 0.00 | 114 |
| gecikme 40 ms | 0.00 | 0.00 | 115 |
| gecikme 100 ms | 0.00 | 0.00 | 115 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
