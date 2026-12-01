# Tasarım raporu — B — pareto-3 (body, koşu 70007)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/B/70007

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7554 |
| chassis_width | 0.6197 |
| wheelbase | 0.337 |
| track | 0.9429 |
| wheel_diameter | 0.3205 |
| wheel_width | 0.07127 |
| sensor_height | 0.08083 |
| sensor_range | 6.275 |
| sensor_fov | 126.3 |
| battery_wh | 391.5 |
| gear_ratio | 23.33 |
| motor | M4-güçlü |
| dış uzunluk × genişlik | 0.755 × 1.014 m |
| yerden yükseklik | 120 mm |

## Kütle dağılımı

- Toplam kütle **27.15 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 24.2, y = 0.0, z = 2.0 mm; yerden 162 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 3.0024, Iyy = 1.1380, Izz = 3.9669, Ixy = 0.00e+00, Ixz = 5.49e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 152.3 N, arka 114.0 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 41.6°, geri 49.9°, yanal 72.3°/72.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 28.34 N·m (sürücü akım sınırı 25 A), boşta hız 17.1 rad/s, motor en büyük mekanik güç 412 W (akım sınırıyla; teorik V²/4R = 480 W), sürekli akım 10.0 A.
- Düz zemin en büyük hız (analitik) 2.72 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 28.34 N·m (kapasitenin %100'i), en büyük RMS tork 9.05 N·m, tepe motor elektrik gücü 600 W, ısıl durum en çok 0.02 (1 = sürekli sınır), tepe batarya akımı 59.4 A (sınır 48.9 A).

## Batarya enerji gereksinimi

- Kapasite 392 Wh = 1410 kJ; sabit yük 5.6 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.275 Wh (kapasitenin %0.07'i); başarılı parkur ortalaması 0.186 Wh; ilerleme başına 97 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 11.6 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 1.00 | 1.00 | 3.1 | 97 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.6 | 101 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 3.2 | 94 | 0.00 | 0.00 | 0.0 | — |
| C0 | 1.00 | 1.00 | 2.7 | 101 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.8 | 145 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.2 | 217 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.1 | 327 | 0.00 | 0.00 | 0.0 | — |
| D | 0.10 | 0.20 | 8.9 | 2474 | 0.00 | 0.50 | 28.8 | hız sınırı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 94 |
| kütle+20% | 1.00 | 1.00 | 107 |
| kütle−20% | 0.80 | 1.00 | 85 |
| sürtünme×0.7 | 0.90 | 0.90 | 187 |
| sürtünme×1.3 | 1.00 | 1.00 | 98 |
| verim×0.85 | 1.00 | 1.00 | 106 |
| gürültü×3 | 1.00 | 1.00 | 95 |
| gecikme 40 ms | 1.00 | 1.00 | 96 |
| gecikme 100 ms | 1.00 | 1.00 | 116 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
