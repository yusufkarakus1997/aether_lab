# Tasarım raporu — A — en-iyi-body (body, koşu 70006)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/A/70006

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.3573 |
| chassis_width | 0.2969 |
| wheelbase | 0.1592 |
| track | 0.8138 |
| wheel_diameter | 0.1468 |
| wheel_width | 0.03132 |
| sensor_height | 0.2491 |
| sensor_range | 5.769 |
| sensor_fov | 262.9 |
| battery_wh | 45.71 |
| gear_ratio | 25.89 |
| motor | M1-küçük |
| dış uzunluk × genişlik | 0.357 × 0.845 m |
| yerden yükseklik | 33 mm |

## Kütle dağılımı

- Toplam kütle **5.58 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = 2.7, y = 0.0, z = 27.4 mm; yerden 101 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.2186, Iyy = 0.0856, Izz = 0.2388, Ixy = 0.00e+00, Ixz = -1.01e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 28.3 N, arka 26.4 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 37.4°, geri 39.2°, yanal 76.6°/76.6°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 1.38 N·m (sürücü akım sınırı 3 A), boşta hız 42.1 rad/s, motor en büyük mekanik güç 18 W (akım sınırıyla; teorik V²/4R = 18 W), sürekli akım 0.8 A.
- Düz zemin en büyük hız (analitik) 2.79 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 1.38 N·m (kapasitenin %100'i), en büyük RMS tork 0.46 N·m, tepe motor elektrik gücü 72 W, ısıl durum en çok 0.04 (1 = sürekli sınır), tepe batarya akımı 6.3 A (sınır 5.7 A).

## Batarya enerji gereksinimi

- Kapasite 46 Wh = 165 kJ; sabit yük 6.0 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.053 Wh (kapasitenin %0.12'i); başarılı parkur ortalaması 0.045 Wh; ilerleme başına 22 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 6.0 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (A) | 1.00 | 1.00 | 3.3 | 22 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.5 | 22 | 0.00 | 0.00 | 0.0 | — |
| B | 0.60 | 0.70 | 3.5 | 193 | 0.00 | 0.30 | 0.8 | hız sınırı |
| C0 | 1.00 | 1.00 | 2.6 | 23 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.1 | 37 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.9 | 58 | 0.00 | 0.00 | 0.0 | — |
| C30 | 0.00 | 0.00 | — | 377 | 0.00 | 1.00 | 0.0 | — |
| D | 0.20 | 0.20 | 8.9 | 593 | 0.00 | 0.80 | 7.1 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 22 |
| kütle+20% | 1.00 | 1.00 | 24 |
| kütle−20% | 0.00 | 1.00 | 20 |
| sürtünme×0.7 | 1.00 | 1.00 | 21 |
| sürtünme×1.3 | 1.00 | 1.00 | 23 |
| verim×0.85 | 1.00 | 1.00 | 25 |
| gürültü×3 | 1.00 | 1.00 | 22 |
| gecikme 40 ms | 1.00 | 1.00 | 23 |
| gecikme 100 ms | 1.00 | 1.00 | 27 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
