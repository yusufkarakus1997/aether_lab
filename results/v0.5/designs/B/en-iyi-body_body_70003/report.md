# Tasarım raporu — B — en-iyi-body (body, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/B/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7707 |
| chassis_width | 0.3124 |
| wheelbase | 0.2687 |
| track | 0.8266 |
| wheel_diameter | 0.2287 |
| wheel_width | 0.04211 |
| sensor_height | 0.1224 |
| sensor_range | 7.065 |
| sensor_fov | 103.2 |
| battery_wh | 85.37 |
| gear_ratio | 32.44 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.771 × 0.869 m |
| yerden yükseklik | 74 mm |

## Kütle dağılımı

- Toplam kütle **10.52 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 8.9, y = 0.0, z = 9.0 mm; yerden 123 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.6187, Iyy = 0.3699, Izz = 0.9349, Ixy = 0.00e+00, Ixz = -8.54e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 55.0 N, arka 48.2 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 45.5°, geri 49.3°, yanal 74.1°/74.1°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 6.31 N·m (sürücü akım sınırı 8 A), boşta hız 24.7 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.75 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 6.31 N·m (kapasitenin %100'i), en büyük RMS tork 1.92 N·m, tepe motor elektrik gücü 191 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 16.0 A (sınır 10.7 A).

## Batarya enerji gereksinimi

- Kapasite 85 Wh = 307 kJ; sabit yük 5.6 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.116 Wh (kapasitenin %0.14'i); başarılı parkur ortalaması 0.073 Wh; ilerleme başına 38 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 6.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 1.00 | 1.00 | 3.1 | 38 | 0.00 | 0.00 | 0.1 | — |
| A | 1.00 | 1.00 | 3.5 | 37 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 3.2 | 38 | 0.00 | 0.00 | 0.1 | — |
| C0 | 1.00 | 1.00 | 2.6 | 38 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.9 | 55 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.3 | 83 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.4 | 138 | 0.00 | 0.00 | 0.0 | — |
| D | 0.20 | 0.20 | 6.6 | 1186 | 0.00 | 0.80 | 5.1 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 38 |
| kütle+20% | 0.90 | 0.90 | 103 |
| kütle−20% | 0.90 | 0.90 | 80 |
| sürtünme×0.7 | 0.90 | 0.90 | 91 |
| sürtünme×1.3 | 0.80 | 0.90 | 144 |
| verim×0.85 | 0.90 | 0.90 | 102 |
| gürültü×3 | 1.00 | 1.00 | 38 |
| gecikme 40 ms | 0.80 | 1.00 | 38 |
| gecikme 100 ms | 0.80 | 0.90 | 97 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
