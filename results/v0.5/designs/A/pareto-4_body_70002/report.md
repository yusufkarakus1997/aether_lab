# Tasarım raporu — A — pareto-4 (body, koşu 70002)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/A/70002

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7723 |
| chassis_width | 0.2981 |
| wheelbase | 0.1978 |
| track | 0.6548 |
| wheel_diameter | 0.1861 |
| wheel_width | 0.03005 |
| sensor_height | 0.03983 |
| sensor_range | 7.232 |
| sensor_fov | 198.1 |
| battery_wh | 183.9 |
| gear_ratio | 26.06 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.772 × 0.685 m |
| yerden yükseklik | 53 mm |

## Kütle dağılımı

- Toplam kütle **9.53 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 37.1, y = 0.0, z = 7.4 mm; yerden 100 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.2265, Iyy = 0.3833, Izz = 0.5786, Ixy = 0.00e+00, Ixz = 2.52e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 64.3 N, arka 29.2 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 31.6°, geri 53.6°, yanal 73.7°/73.7°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 5.07 N·m (sürücü akım sınırı 8 A), boşta hız 30.7 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.77 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 5.07 N·m (kapasitenin %100'i), en büyük RMS tork 1.54 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.03 (1 = sürekli sınır), tepe batarya akımı 32.6 A (sınır 23.0 A).

## Batarya enerji gereksinimi

- Kapasite 184 Wh = 662 kJ; sabit yük 6.0 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.102 Wh (kapasitenin %0.06'i); başarılı parkur ortalaması 0.072 Wh; ilerleme başına 35 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 15.0 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.3 | 35 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.5 | 36 | 0.00 | 0.00 | 0.0 | — |
| B | 0.30 | 0.60 | 3.0 | 420 | 0.00 | 0.40 | 6.1 | hız sınırı |
| C0 | 1.00 | 1.00 | 2.6 | 38 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.8 | 55 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.3 | 83 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.3 | 131 | 0.00 | 0.00 | 0.0 | — |
| D | 0.80 | 0.80 | 7.2 | 203 | 0.00 | 0.20 | 0.0 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 36 |
| kütle+20% | 1.00 | 1.00 | 40 |
| kütle−20% | 1.00 | 1.00 | 32 |
| sürtünme×0.7 | 1.00 | 1.00 | 37 |
| sürtünme×1.3 | 1.00 | 1.00 | 37 |
| verim×0.85 | 1.00 | 1.00 | 41 |
| gürültü×3 | 1.00 | 1.00 | 36 |
| gecikme 40 ms | 1.00 | 1.00 | 43 |
| gecikme 100 ms | 0.20 | 0.20 | 856 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
