# Tasarım raporu — C20 — en-iyi-body (body, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/C20/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.4043 |
| chassis_width | 0.4238 |
| wheelbase | 0.1768 |
| track | 1.09 |
| wheel_diameter | 0.1333 |
| wheel_width | 0.03343 |
| sensor_height | 0.001572 |
| sensor_range | 6.832 |
| sensor_fov | 261.2 |
| battery_wh | 90.22 |
| gear_ratio | 17.06 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.404 × 1.123 m |
| yerden yükseklik | 27 mm |

## Kütle dağılımı

- Toplam kütle **7.36 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -3.5, y = 0.0, z = 9.6 mm; yerden 76 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.3536, Iyy = 0.0862, Izz = 0.4192, Ixy = 0.00e+00, Ixz = -3.21e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 34.7 N, arka 37.5 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 50.3°, geri 48.1°, yanal 82.3°/82.3°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 3.32 N·m (sürücü akım sınırı 8 A), boşta hız 46.9 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 3.00 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 3.32 N·m (kapasitenin %100'i), en büyük RMS tork 1.12 N·m, tepe motor elektrik gücü 178 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 13.3 A (sınır 11.3 A).

## Batarya enerji gereksinimi

- Kapasite 90 Wh = 325 kJ; sabit yük 6.2 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.129 Wh (kapasitenin %0.14'i); başarılı parkur ortalaması 0.107 Wh; ilerleme başına 65 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 4.0 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 1.00 | 1.00 | 2.9 | 65 | 0.00 | 0.00 | 0.0 | — |
| A | 0.00 | 1.00 | 3.2 | 31 | 0.00 | 0.00 | 0.0 | hız sınırı |
| B | 0.00 | 0.60 | 3.0 | 466 | 0.00 | 0.40 | 18.7 | hız sınırı |
| C0 | 0.00 | 1.00 | 2.4 | 33 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C10 | 0.00 | 1.00 | 2.6 | 47 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C20 | 1.00 | 1.00 | 2.9 | 65 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 3.8 | 108 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 2493 | 0.00 | 0.20 | 3.0 | hız sınırı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 65 |
| kütle+20% | 1.00 | 1.00 | 75 |
| kütle−20% | 0.20 | 1.00 | 56 |
| sürtünme×0.7 | 1.00 | 1.00 | 78 |
| sürtünme×1.3 | 1.00 | 1.00 | 63 |
| verim×0.85 | 1.00 | 1.00 | 75 |
| gürültü×3 | 1.00 | 1.00 | 65 |
| gecikme 40 ms | 1.00 | 1.00 | 69 |
| gecikme 100 ms | 0.90 | 0.90 | 177 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
