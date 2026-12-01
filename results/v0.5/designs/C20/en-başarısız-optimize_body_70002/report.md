# Tasarım raporu — C20 — en-başarısız-optimize (body, koşu 70002)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/C20/70002

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.4328 |
| chassis_width | 0.401 |
| wheelbase | 0.2699 |
| track | 0.8447 |
| wheel_diameter | 0.1106 |
| wheel_width | 0.06145 |
| sensor_height | 0.2301 |
| sensor_range | 2.723 |
| sensor_fov | 249.8 |
| battery_wh | 230.7 |
| gear_ratio | 13.36 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.433 × 0.906 m |
| yerden yükseklik | 15 mm |

## Kütle dağılımı

- Toplam kütle **8.69 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 31.3, y = 0.0, z = 12.9 mm; yerden 68 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.3056, Iyy = 0.1603, Izz = 0.4081, Ixy = 0.00e+00, Ixz = -5.88e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 52.5 N, arka 32.8 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 56.7°, geri 67.7°, yanal 81.4°/81.4°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 2.60 N·m (sürücü akım sınırı 8 A), boşta hız 59.9 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 3.13 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 2.60 N·m (kapasitenin %100'i), en büyük RMS tork 1.01 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.04 (1 = sürekli sınır), tepe batarya akımı 32.6 A (sınır 28.8 A).

## Batarya enerji gereksinimi

- Kapasite 231 Wh = 830 kJ; sabit yük 5.6 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.174 Wh (kapasitenin %0.08'i); başarılı parkur ortalaması 0.141 Wh; ilerleme başına 86 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 7.7 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (C20) | 0.45 | 1.00 | 2.9 | 86 | 0.00 | 0.00 | 0.0 | hız sınırı |
| A | 0.00 | 1.00 | 3.1 | 43 | 0.00 | 0.00 | 0.0 | hız sınırı |
| B | 0.00 | 0.60 | 2.9 | 463 | 0.00 | 0.40 | 2.1 | hız sınırı |
| C0 | 0.00 | 1.00 | 2.3 | 45 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C10 | 0.00 | 1.00 | 2.5 | 62 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C20 | 0.30 | 1.00 | 2.9 | 87 | 0.00 | 0.00 | 0.0 | hız sınırı |
| C30 | 1.00 | 1.00 | 3.9 | 138 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.20 | 6.5 | 1574 | 0.00 | 0.70 | 19.1 | hız sınırı |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 0.30 | 1.00 | 87 |
| kütle+20% | 1.00 | 1.00 | 101 |
| kütle−20% | 0.00 | 1.00 | 74 |
| sürtünme×0.7 | 0.50 | 1.00 | 103 |
| sürtünme×1.3 | 0.30 | 1.00 | 86 |
| verim×0.85 | 1.00 | 1.00 | 102 |
| gürültü×3 | 0.30 | 1.00 | 87 |
| gecikme 40 ms | 0.40 | 1.00 | 95 |
| gecikme 100 ms | 0.40 | 0.50 | 1215 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
