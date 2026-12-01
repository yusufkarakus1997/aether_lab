# Tasarım raporu — B — en-iyi-coevo (coevo, koşu 70003)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `coevo` · kontrolcü: sinir ağı 14-12-2 · koşu: coevo/B/70003

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.7403 |
| chassis_width | 0.4937 |
| wheelbase | 0.2879 |
| track | 0.799 |
| wheel_diameter | 0.2625 |
| wheel_width | 0.07008 |
| sensor_height | 0.09674 |
| sensor_range | 7.471 |
| sensor_fov | 138.5 |
| battery_wh | 87.36 |
| gear_ratio | 21.48 |
| motor | M5-verimli |
| dış uzunluk × genişlik | 0.740 × 0.869 m |
| yerden yükseklik | 91 mm |

## Kütle dağılımı

- Toplam kütle **17.85 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 1.2, y = 0.0, z = 5.2 mm; yerden 136 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.4072, Iyy = 0.6416, Izz = 1.9536, Ixy = 0.00e+00, Ixz = -1.00e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 88.3 N, arka 86.8 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 46.3°, geri 46.8°, yanal 72.6°/72.6°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 15.66 N·m (sürücü akım sınırı 18 A), boşta hız 22.3 rad/s, motor en büyük mekanik güç 270 W (akım sınırıyla; teorik V²/4R = 288 W), sürekli akım 7.0 A.
- Düz zemin en büyük hız (analitik) 2.92 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 15.66 N·m (kapasitenin %100'i), en büyük RMS tork 4.09 N·m, tepe motor elektrik gücü 315 W, ısıl durum en çok 0.02 (1 = sürekli sınır), tepe batarya akımı 22.8 A (sınır 10.9 A).

## Batarya enerji gereksinimi

- Kapasite 87 Wh = 314 kJ; sabit yük 5.8 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.164 Wh (kapasitenin %0.19'i); başarılı parkur ortalaması 0.104 Wh; ilerleme başına 65 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 3.9 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 0.95 | 0.95 | 4.0 | 65 | 0.00 | 0.00 | 0.1 | sayısal anomali |
| A | 1.00 | 1.00 | 4.2 | 52 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 4.0 | 54 | 0.00 | 0.00 | 0.2 | — |
| C0 | 1.00 | 1.00 | 3.2 | 52 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.4 | 73 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.9 | 109 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 5.1 | 178 | 0.00 | 0.00 | 0.0 | — |
| D | 0.10 | 0.10 | 8.5 | 1351 | 0.00 | 0.90 | 33.1 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 54 |
| kütle+20% | 0.90 | 0.90 | 126 |
| kütle−20% | 1.00 | 1.00 | 46 |
| sürtünme×0.7 | 0.90 | 0.90 | 108 |
| sürtünme×1.3 | 1.00 | 1.00 | 59 |
| verim×0.85 | 1.00 | 1.00 | 61 |
| gürültü×3 | 1.00 | 1.00 | 54 |
| gecikme 40 ms | 1.00 | 1.00 | 54 |
| gecikme 100 ms | 1.00 | 1.00 | 56 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
