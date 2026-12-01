# Tasarım raporu — B — en-iyi-coevo_classic (coevo_classic, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo_classic` · kontrolcü: klasik (evrimleşmiş parametreler) · koşu: coevo_classic/B/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.8176 |
| chassis_width | 0.4483 |
| wheelbase | 0.3197 |
| track | 0.8683 |
| wheel_diameter | 0.3053 |
| wheel_width | 0.03397 |
| sensor_height | 0.1125 |
| sensor_range | 7.02 |
| sensor_fov | 64.42 |
| battery_wh | 55.4 |
| gear_ratio | 41.65 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.818 × 0.902 m |
| yerden yükseklik | 113 mm |

## Kütle dağılımı

- Toplam kütle **13.14 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 6.1, y = 0.0, z = 7.0 mm; yerden 160 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.0456, Iyy = 0.5878, Izz = 1.5462, Ixy = 0.00e+00, Ixz = -8.22e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 66.9 N, arka 62.0 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 43.9°, geri 46.1°, yanal 70.5°/70.5°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 8.10 N·m (sürücü akım sınırı 8 A), boşta hız 19.2 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.86 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 8.10 N·m (kapasitenin %100'i), en büyük RMS tork 2.56 N·m, tepe motor elektrik gücü 165 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 10.7 A (sınır 6.9 A).

## Batarya enerji gereksinimi

- Kapasite 55 Wh = 199 kJ; sabit yük 5.4 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.113 Wh (kapasitenin %0.20'i); başarılı parkur ortalaması 0.077 Wh; ilerleme başına 40 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 4.0 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 0.95 | 1.00 | 3.3 | 40 | 0.00 | 0.00 | 0.0 | hız sınırı |
| A | 1.00 | 1.00 | 3.7 | 40 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 3.4 | 40 | 0.00 | 0.00 | 0.0 | — |
| C0 | 1.00 | 1.00 | 2.8 | 43 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.2 | 64 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 4.2 | 99 | 0.00 | 0.00 | 0.0 | — |
| C30 | 0.70 | 0.70 | 6.5 | 261 | 0.00 | 0.30 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2835 | 0.00 | 0.90 | 16.1 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 40 |
| kütle+20% | 1.00 | 1.00 | 47 |
| kütle−20% | 0.90 | 1.00 | 33 |
| sürtünme×0.7 | 1.00 | 1.00 | 38 |
| sürtünme×1.3 | 1.00 | 1.00 | 45 |
| verim×0.85 | 1.00 | 1.00 | 49 |
| gürültü×3 | 1.00 | 1.00 | 40 |
| gecikme 40 ms | 0.90 | 0.90 | 89 |
| gecikme 100 ms | 1.00 | 1.00 | 39 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
