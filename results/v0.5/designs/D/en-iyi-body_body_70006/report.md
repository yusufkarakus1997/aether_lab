# Tasarım raporu — D — en-iyi-body (body, koşu 70006)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/D/70006

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.2724 |
| chassis_width | 0.4002 |
| wheelbase | 0.2062 |
| track | 0.5123 |
| wheel_diameter | 0.1442 |
| wheel_width | 0.04162 |
| sensor_height | 0.02009 |
| sensor_range | 2.413 |
| sensor_fov | 133.3 |
| battery_wh | 89.72 |
| gear_ratio | 20.05 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.350 × 0.554 m |
| yerden yükseklik | 32 mm |

## Kütle dağılımı

- Toplam kütle **6.82 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -3.0, y = 0.0, z = 9.6 mm; yerden 82 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 0.1590, Iyy = 0.0646, Izz = 0.2040, Ixy = 0.00e+00, Ixz = -1.88e-03, Iyz = 0.00e+00.
- Statik aks yükleri: ön 32.5 N, arka 34.4 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 52.4°, geri 50.8°, yanal 73.6°/73.6°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 3.90 N·m (sürücü akım sınırı 8 A), boşta hız 39.9 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.78 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 3.90 N·m (kapasitenin %100'i), en büyük RMS tork 1.37 N·m, tepe motor elektrik gücü 191 W, ısıl durum en çok 0.06 (1 = sürekli sınır), tepe batarya akımı 16.3 A (sınır 11.2 A).

## Batarya enerji gereksinimi

- Kapasite 90 Wh = 323 kJ; sabit yük 5.1 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.190 Wh (kapasitenin %0.21'i); başarılı parkur ortalaması 0.144 Wh; ilerleme başına 41 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 6.3 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (D) | 1.00 | 1.00 | 5.5 | 41 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.4 | 32 | 0.00 | 0.00 | 0.0 | — |
| B | 0.60 | 0.90 | 3.3 | 143 | 0.00 | 0.10 | 2.7 | hız sınırı |
| C0 | 1.00 | 1.00 | 2.6 | 33 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 2.8 | 45 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.2 | 64 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.2 | 100 | 0.00 | 0.00 | 0.0 | — |
| D | 1.00 | 1.00 | 5.5 | 40 | 0.00 | 0.00 | 0.0 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 40 |
| kütle+20% | 1.00 | 1.00 | 43 |
| kütle−20% | 1.00 | 1.00 | 37 |
| sürtünme×0.7 | 1.00 | 1.00 | 39 |
| sürtünme×1.3 | 1.00 | 1.00 | 42 |
| verim×0.85 | 1.00 | 1.00 | 44 |
| gürültü×3 | 1.00 | 1.00 | 46 |
| gecikme 40 ms | 1.00 | 1.00 | 410 |
| gecikme 100 ms | 0.00 | 0.00 | 3648 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
