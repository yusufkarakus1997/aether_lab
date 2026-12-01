# Tasarım raporu — B — pareto-2 (body, koşu 70005)

> Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı mühendislik doğrulaması gerektirir.

Kol: `body` · kontrolcü: klasik (sabit) · koşu: body/B/70005

## Boyutlar

| Nicelik | Değer |
|---|---|
| chassis_length | 0.564 |
| chassis_width | 0.6427 |
| wheelbase | 0.4357 |
| track | 1.075 |
| wheel_diameter | 0.2503 |
| wheel_width | 0.04741 |
| sensor_height | 0.1484 |
| sensor_range | 1.692 |
| sensor_fov | 84.2 |
| battery_wh | 169.1 |
| gear_ratio | 36.39 |
| motor | M2-orta |
| dış uzunluk × genişlik | 0.686 × 1.122 m |
| yerden yükseklik | 85 mm |

## Kütle dağılımı

- Toplam kütle **13.58 kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) x = -22.5, y = 0.0, z = 5.5 mm; yerden 131 mm.
- Atalet tensörü (KM'de, kg·m²): Ixx = 1.5852, Iyy = 0.5816, Izz = 2.0982, Ixy = 0.00e+00, Ixz = -1.33e-02, Iyz = 0.00e+00.
- Statik aks yükleri: ön 59.7 N, arka 73.5 N.
- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri 61.5°, geri 56.2°, yanal 76.9°/76.9°.

## Motor ve güç gereksinimi

- Kapasite (tekerlek başına): en büyük tork 7.07 N·m (sürücü akım sınırı 8 A), boşta hız 22.0 rad/s, motor en büyük mekanik güç 72 W (akım sınırıyla; teorik V²/4R = 72 W), sürekli akım 2.5 A.
- Düz zemin en büyük hız (analitik) 2.68 m/s; tork sınırlı en büyük eğim 90.0°.
- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku 7.07 N·m (kapasitenin %100'i), en büyük RMS tork 2.71 N·m, tepe motor elektrik gücü 192 W, ısıl durum en çok 0.05 (1 = sürekli sınır), tepe batarya akımı 22.9 A (sınır 21.1 A).

## Batarya enerji gereksinimi

- Kapasite 169 Wh = 609 kJ; sabit yük 4.8 W (elektronik + sensör).
- Değerlendirme parkurlarında en çok 0.138 Wh (kapasitenin %0.08'i); başarılı parkur ortalaması 0.094 Wh; ilerleme başına 49 J/m.
- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): 9.9 km.

## Performans

Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.

| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |
|---|---|---|---|---|---|---|---|---|
| ev (B) | 1.00 | 1.00 | 3.3 | 49 | 0.00 | 0.00 | 0.0 | — |
| A | 1.00 | 1.00 | 3.6 | 48 | 0.00 | 0.00 | 0.0 | — |
| B | 1.00 | 1.00 | 3.4 | 51 | 0.00 | 0.00 | 0.0 | — |
| C0 | 1.00 | 1.00 | 2.7 | 50 | 0.00 | 0.00 | 0.0 | — |
| C10 | 1.00 | 1.00 | 3.0 | 72 | 0.00 | 0.00 | 0.0 | — |
| C20 | 1.00 | 1.00 | 3.6 | 111 | 0.00 | 0.00 | 0.0 | — |
| C30 | 1.00 | 1.00 | 4.8 | 181 | 0.00 | 0.00 | 0.0 | — |
| D | 0.00 | 0.00 | — | 30597 | 0.20 | 0.00 | 0.4 | — |

Model belirsizliği altında (ev ortamı):

| Bozulma | Geçerli başarı | Ham başarı | J/m |
|---|---|---|---|
| nominal | 1.00 | 1.00 | 51 |
| kütle+20% | 1.00 | 1.00 | 60 |
| kütle−20% | 1.00 | 1.00 | 42 |
| sürtünme×0.7 | 0.90 | 0.90 | 87 |
| sürtünme×1.3 | 1.00 | 1.00 | 58 |
| verim×0.85 | 1.00 | 1.00 | 61 |
| gürültü×3 | 1.00 | 1.00 | 51 |
| gecikme 40 ms | 1.00 | 1.00 | 50 |
| gecikme 100 ms | 1.00 | 1.00 | 52 |

## Kısıtlar

Statik: hepsi sağlanıyor

## Üretilebilirlik notları

- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.
- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.
- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.
- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.
