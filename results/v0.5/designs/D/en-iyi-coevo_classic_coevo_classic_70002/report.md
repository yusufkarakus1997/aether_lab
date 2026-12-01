# Tasarım raporu — D — en-iyi-coevo_classic (coevo_classic, koşu 70002)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo_classic` · kontrolcü: klasik (evrimleşmiş parametreler) · koşu: coevo_classic/D/70002

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7751 |
| chassis_width | 0.3278 |
| wheelbase | 0.2396 |
| track | 0.4984 |
| wheel_diameter | 0.1615 |
| wheel_width | 0.03379 |
| sensor_height | 0.07087 |
| sensor_range | 7.768 |
| sensor_fov | 158.2 |
| battery_wh | 172.2 |
| gear_ratio | 22.91 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.775 × 0.532 m |
| yerden yükseklik | 41 mm |

## Kütle dağılımı

- Toplam kütle **9.50 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 4.4, y = 0.0, z = 8.3 mm; yerden 89 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.1622, Iyy = 0.3097, Izz = 0.4391, Ixy = 0.00e+00, Ixz = -5.46e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 48.3 N, arka 44.9 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 52.4°, geri 54.4°, yanal 71.5°/71.5°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 4.45 N·m (sürücü akım sınırı 8 A), boşta hız 34.9 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.73 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 4.45 N·m (kapasitenin %100'i), en büyük RMS tork 1.74 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.08 (1 = sürekli sınır), tepe batarya akımı 24.5 A (sınır 21.5 A).

## Batarya enerji gereksinimi

- Kapasite 172 Wh = 620 kJ; sabit yük 5.9 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.258 Wh (kapasitenin %0.15'i); başarılı parkur ortalaması 0.203 Wh; ilerleme başına 58 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 8.5 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 1.00 | 1.00 | 5.8 | 58 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.4 | 43 | 0.00 | 0.00 | 0.0 | — |
| B | 0.00 | 0.60 | 3.0 | 372 | 0.00 | 0.40 | 4.0 | hız sınırı |
| C0 | 1.00 | 1.00 | 2.5 | 44 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.7 | 59 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.2 | 85 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.2 | 132 | 0.00 | 0.00 | 0.0 | — |
| D | 1.00 | 1.00 | 5.7 | 56 | 0.00 | 0.00 | 0.0 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 56 |
| kütle+20% | 1.00 | 1.00 | 62 |
| kütle−20% | 0.90 | 1.00 | 49 |
| sürtünme×0.7 | 1.00 | 1.00 | 73 |
| sürtünme×1.3 | 1.00 | 1.00 | 57 |
| verim×0.85 | 1.00 | 1.00 | 64 |
| gürültü×3 | 1.00 | 1.00 | 62 |
| gecikme 40 ms | 1.00 | 1.00 | 491 |
| gecikme 100 ms | 0.00 | 0.00 | 1861 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
