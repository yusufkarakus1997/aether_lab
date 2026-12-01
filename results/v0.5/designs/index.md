# V0.5 — Dışa aktarılan tasarımlar

> Simülasyon çıktısı; üretime hazır DEĞİL. Katalog değerleri varsayımsal. Fizik modeli kısmen doğrulandı (docs/V0.5_FIZIK_DOGRULAMA.md).

Ölçütler ayrık değerlendirme parkurlarında (ev ortamı, 20 parkur): geçerli başarı, başarılı parkur süresi, J/m.

## A

| Etiket | Kol | Koşu | Geçerli başarı | Süre (s) | J/m | Kütle (kg) | Maliyet (€) | Tasarım |
|---|---|---|---|---|---|---|---|---|
| [en-iyi-body](A/en-iyi-body_body_70006/report.md) | body | 70006 | 1.00 | 3.3 | 22 | 5.6 | 455 | 0.36×0.30 m, dış genişlik 0.85 m, Ø0.15 m, dingil/iz 0.16/0.81, M1-küçük 26:1, 46 Wh, sensör 5.8 m/263° h=0.25, 5.6 kg, 455 € |
| [en-iyi-coevo_classic](A/en-iyi-coevo_classic_coevo_classic_70005/report.md) | coevo_classic | 70005 | 1.00 | 3.7 | 25 | 6.6 | 391 | 0.64×0.30 m, dış genişlik 0.97 m, Ø0.14 m, dingil/iz 0.26/0.93, M1-küçük 28:1, 46 Wh, sensör 1.7 m/169° h=0.08, 6.6 kg, 391 € |
| [en-iyi-coevo](A/en-iyi-coevo_coevo_70004/report.md) | coevo | 70004 | 1.00 | 3.4 | 24 | 8.6 | 1057 | 0.43×0.38 m, dış genişlik 0.60 m, Ø0.14 m, dingil/iz 0.16/0.55, M5-verimli 6:1, 24 Wh, sensör 5.0 m/144° h=0.23, 8.6 kg, 1057 € |
| [en-iyi-brain](A/en-iyi-brain_brain_70000/report.md) | brain | 70000 | 1.00 | 5.9 | 68 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-iyi-random](A/en-iyi-random_random_70005/report.md) | random | 70005 | 0.75 | 13.7 | 338 | 16.7 | 1053 | 0.68×0.39 m, dış genişlik 0.75 m, Ø0.29 m, dingil/iz 0.61/0.71, M4-güçlü 6:1, 90 Wh, sensör 4.2 m/242° h=0.18, 16.7 kg, 1053 € |
| [pareto-1](A/pareto-1_body_70006/report.md) | body | 70006 | 1.00 | 3.3 | 22 | 5.6 | 455 | 0.36×0.30 m, dış genişlik 0.85 m, Ø0.15 m, dingil/iz 0.16/0.81, M1-küçük 26:1, 46 Wh, sensör 5.8 m/263° h=0.25, 5.6 kg, 455 € |
| [pareto-2](A/pareto-2_coevo_classic_70005/report.md) | coevo_classic | 70005 | 1.00 | 3.7 | 25 | 6.6 | 391 | 0.64×0.30 m, dış genişlik 0.97 m, Ø0.14 m, dingil/iz 0.26/0.93, M1-küçük 28:1, 46 Wh, sensör 1.7 m/169° h=0.08, 6.6 kg, 391 € |
| [pareto-3](A/pareto-3_body_70007/report.md) | body | 70007 | 1.00 | 3.3 | 33 | 12.8 | 1298 | 0.69×0.49 m, dış genişlik 0.97 m, Ø0.19 m, dingil/iz 0.21/0.93, M5-verimli 17:1, 110 Wh, sensör 6.9 m/122° h=0.12, 12.8 kg, 1298 € |
| [pareto-4](A/pareto-4_body_70002/report.md) | body | 70002 | 1.00 | 3.3 | 35 | 9.5 | 653 | 0.77×0.30 m, dış genişlik 0.68 m, Ø0.19 m, dingil/iz 0.20/0.65, M2-orta 26:1, 184 Wh, sensör 7.2 m/198° h=0.04, 9.5 kg, 653 € |
| [pareto-5](A/pareto-5_coevo_classic_70003/report.md) | coevo_classic | 70003 | 1.00 | 3.1 | 37 | 10.3 | 665 | 0.51×0.50 m, dış genişlik 0.99 m, Ø0.20 m, dingil/iz 0.23/0.95, M2-orta 27:1, 145 Wh, sensör 7.7 m/263° h=0.05, 10.3 kg, 665 € |
| [en-başarısız-optimize](A/en-başarısız-optimize_brain_70007/report.md) | brain | 70007 | 0.35 | 4.7 | 281 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-başarısız](A/en-başarısız_random_70000/report.md) | random | 70000 | 0.00 | — | 118 | 23.1 | 900 | 0.82×0.61 m, dış genişlik 0.91 m, Ø0.22 m, dingil/iz 0.24/0.77, M3-büyük 19:1, 347 Wh, sensör 3.1 m/118° h=0.14, 23.1 kg, 900 € |
| [referans](A/referans/report.md) | ref | — | 1.00 | 3.7 | 58 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [tarım-benzeri](A/tarım-benzeri/report.md) | ref | — | 1.00 | 6.9 | 253 | 48.8 | 1574 | 1.00×0.70 m, dış genişlik 1.07 m, Ø0.40 m, dingil/iz 0.75/0.95, M4-güçlü 60:1, 500 Wh, sensör 6.0 m/180° h=0.30, 48.8 kg, 1574 € |

## B

| Etiket | Kol | Koşu | Geçerli başarı | Süre (s) | J/m | Kütle (kg) | Maliyet (€) | Tasarım |
|---|---|---|---|---|---|---|---|---|
| [en-iyi-body](B/en-iyi-body_body_70003/report.md) | body | 70003 | 1.00 | 3.1 | 38 | 10.5 | 584 | 0.77×0.31 m, dış genişlik 0.87 m, Ø0.23 m, dingil/iz 0.27/0.83, M2-orta 32:1, 85 Wh, sensör 7.1 m/103° h=0.12, 10.5 kg, 584 € |
| [en-iyi-coevo_classic](B/en-iyi-coevo_classic_coevo_classic_70003/report.md) | coevo_classic | 70003 | 0.95 | 3.3 | 40 | 13.1 | 591 | 0.82×0.45 m, dış genişlik 0.90 m, Ø0.31 m, dingil/iz 0.32/0.87, M2-orta 42:1, 55 Wh, sensör 7.0 m/64° h=0.11, 13.1 kg, 591 € |
| [en-iyi-coevo](B/en-iyi-coevo_coevo_70003/report.md) | coevo | 70003 | 0.95 | 4.0 | 65 | 17.8 | 1315 | 0.74×0.49 m, dış genişlik 0.87 m, Ø0.26 m, dingil/iz 0.29/0.80, M5-verimli 21:1, 87 Wh, sensör 7.5 m/139° h=0.10, 17.8 kg, 1315 € |
| [en-iyi-brain](B/en-iyi-brain_brain_70006/report.md) | brain | 70006 | 0.25 | 11.1 | 287 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-iyi-random](B/en-iyi-random_random_70005/report.md) | random | 70005 | 0.30 | 8.2 | 535 | 16.7 | 1053 | 0.68×0.39 m, dış genişlik 0.75 m, Ø0.29 m, dingil/iz 0.61/0.71, M4-güçlü 6:1, 90 Wh, sensör 4.2 m/242° h=0.18, 16.7 kg, 1053 € |
| [pareto-1](B/pareto-1_body_70003/report.md) | body | 70003 | 1.00 | 3.1 | 38 | 10.5 | 584 | 0.77×0.31 m, dış genişlik 0.87 m, Ø0.23 m, dingil/iz 0.27/0.83, M2-orta 32:1, 85 Wh, sensör 7.1 m/103° h=0.12, 10.5 kg, 584 € |
| [pareto-2](B/pareto-2_body_70005/report.md) | body | 70005 | 1.00 | 3.3 | 49 | 13.6 | 581 | 0.56×0.64 m, dış genişlik 1.12 m, Ø0.25 m, dingil/iz 0.44/1.07, M2-orta 36:1, 169 Wh, sensör 1.7 m/84° h=0.15, 13.6 kg, 581 € |
| [pareto-3](B/pareto-3_body_70007/report.md) | body | 70007 | 1.00 | 3.1 | 97 | 27.1 | 1341 | 0.76×0.62 m, dış genişlik 1.01 m, Ø0.32 m, dingil/iz 0.34/0.94, M4-güçlü 23:1, 392 Wh, sensör 6.3 m/126° h=0.08, 27.1 kg, 1341 € |
| [en-başarısız-optimize](B/en-başarısız-optimize_brain_70000/report.md) | brain | 70000 | 0.05 | 6.5 | 391 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-başarısız](B/en-başarısız_random_70003/report.md) | random | 70003 | 0.00 | — | 131 | 18.3 | 1248 | 0.58×0.47 m, dış genişlik 0.83 m, Ø0.28 m, dingil/iz 0.34/0.75, M5-verimli 18:1, 43 Wh, sensör 5.6 m/105° h=0.19, 18.3 kg, 1248 € |
| [referans](B/referans/report.md) | ref | — | 0.75 | 3.6 | 235 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [tarım-benzeri](B/tarım-benzeri/report.md) | ref | — | 1.00 | 6.3 | 224 | 48.8 | 1574 | 1.00×0.70 m, dış genişlik 1.07 m, Ø0.40 m, dingil/iz 0.75/0.95, M4-güçlü 60:1, 500 Wh, sensör 6.0 m/180° h=0.30, 48.8 kg, 1574 € |

## C20

| Etiket | Kol | Koşu | Geçerli başarı | Süre (s) | J/m | Kütle (kg) | Maliyet (€) | Tasarım |
|---|---|---|---|---|---|---|---|---|
| [en-iyi-body](C20/en-iyi-body_body_70003/report.md) | body | 70003 | 1.00 | 2.9 | 65 | 7.4 | 599 | 0.40×0.42 m, dış genişlik 1.12 m, Ø0.13 m, dingil/iz 0.18/1.09, M2-orta 17:1, 90 Wh, sensör 6.8 m/261° h=0.00, 7.4 kg, 599 € |
| [en-iyi-coevo_classic](C20/en-iyi-coevo_classic_coevo_classic_70003/report.md) | coevo_classic | 70003 | 1.00 | 2.7 | 65 | 7.9 | 618 | 0.42×0.43 m, dış genişlik 0.99 m, Ø0.16 m, dingil/iz 0.20/0.96, M2-orta 21:1, 96 Wh, sensör 7.6 m/259° h=0.08, 7.9 kg, 618 € |
| [en-iyi-coevo](C20/en-iyi-coevo_coevo_70004/report.md) | coevo | 70004 | 1.00 | 3.1 | 97 | 12.9 | 1284 | 0.48×0.41 m, dış genişlik 0.79 m, Ø0.19 m, dingil/iz 0.31/0.71, M5-verimli 13:1, 94 Wh, sensör 5.8 m/226° h=0.29, 12.9 kg, 1284 € |
| [en-iyi-brain](C20/en-iyi-brain_brain_70003/report.md) | brain | 70003 | 1.00 | 4.0 | 102 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-iyi-random](C20/en-iyi-random_random_70005/report.md) | random | 70005 | 0.35 | 14.7 | 628 | 16.7 | 1053 | 0.68×0.39 m, dış genişlik 0.75 m, Ø0.29 m, dingil/iz 0.61/0.71, M4-güçlü 6:1, 90 Wh, sensör 4.2 m/242° h=0.18, 16.7 kg, 1053 € |
| [pareto-1](C20/pareto-1_body_70003/report.md) | body | 70003 | 1.00 | 2.9 | 65 | 7.4 | 599 | 0.40×0.42 m, dış genişlik 1.12 m, Ø0.13 m, dingil/iz 0.18/1.09, M2-orta 17:1, 90 Wh, sensör 6.8 m/261° h=0.00, 7.4 kg, 599 € |
| [pareto-2](C20/pareto-2_coevo_classic_70003/report.md) | coevo_classic | 70003 | 1.00 | 2.7 | 65 | 7.9 | 618 | 0.42×0.43 m, dış genişlik 0.99 m, Ø0.16 m, dingil/iz 0.20/0.96, M2-orta 21:1, 96 Wh, sensör 7.6 m/259° h=0.08, 7.9 kg, 618 € |
| [pareto-3](C20/pareto-3_brain_70003/report.md) | brain | 70003 | 1.00 | 4.0 | 102 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [pareto-4](C20/pareto-4_brain_70005/report.md) | brain | 70005 | 1.00 | 4.0 | 106 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [pareto-5](C20/pareto-5_brain_70001/report.md) | brain | 70001 | 1.00 | 4.0 | 106 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-başarısız-optimize](C20/en-başarısız-optimize_body_70002/report.md) | body | 70002 | 0.45 | 2.9 | 86 | 8.7 | 618 | 0.43×0.40 m, dış genişlik 0.91 m, Ø0.11 m, dingil/iz 0.27/0.84, M2-orta 13:1, 231 Wh, sensör 2.7 m/250° h=0.23, 8.7 kg, 618 € |
| [en-başarısız](C20/en-başarısız_random_70004/report.md) | random | 70004 | 0.00 | — | 631 | 17.1 | 962 | 0.79×0.58 m, dış genişlik 1.19 m, Ø0.16 m, dingil/iz 0.37/1.07, M4-güçlü 5:1, 34 Wh, sensör 1.0 m/127° h=0.02, 17.1 kg, 962 € |
| [referans](C20/referans/report.md) | ref | — | 1.00 | 3.7 | 103 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [tarım-benzeri](C20/tarım-benzeri/report.md) | ref | — | 1.00 | 6.5 | 384 | 48.8 | 1574 | 1.00×0.70 m, dış genişlik 1.07 m, Ø0.40 m, dingil/iz 0.75/0.95, M4-güçlü 60:1, 500 Wh, sensör 6.0 m/180° h=0.30, 48.8 kg, 1574 € |

## D

| Etiket | Kol | Koşu | Geçerli başarı | Süre (s) | J/m | Kütle (kg) | Maliyet (€) | Tasarım |
|---|---|---|---|---|---|---|---|---|
| [en-iyi-body](D/en-iyi-body_body_70006/report.md) | body | 70006 | 1.00 | 5.5 | 41 | 6.8 | 497 | 0.27×0.40 m, dış genişlik 0.55 m, Ø0.14 m, dingil/iz 0.21/0.51, M2-orta 20:1, 90 Wh, sensör 2.4 m/133° h=0.02, 6.8 kg, 497 € |
| [en-iyi-coevo_classic](D/en-iyi-coevo_classic_coevo_classic_70002/report.md) | coevo_classic | 70002 | 1.00 | 5.8 | 58 | 9.5 | 643 | 0.78×0.33 m, dış genişlik 0.53 m, Ø0.16 m, dingil/iz 0.24/0.50, M2-orta 23:1, 172 Wh, sensör 7.8 m/158° h=0.07, 9.5 kg, 643 € |
| [en-iyi-coevo](D/en-iyi-coevo_coevo_70004/report.md) | coevo | 70004 | 0.55 | 21.0 | 423 | 24.3 | 1453 | 0.92×0.42 m, dış genişlik 0.66 m, Ø0.28 m, dingil/iz 0.53/0.56, M5-verimli 53:1, 156 Wh, sensör 4.7 m/85° h=0.08, 24.3 kg, 1453 € |
| [en-iyi-brain](D/en-iyi-brain_brain_70007/report.md) | brain | 70007 | 0.55 | 12.9 | 474 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [en-iyi-random](D/en-iyi-random_random_70004/report.md) | random | 70004 | 0.05 | 24.5 | 2731 | 20.7 | 1312 | 0.95×0.33 m, dış genişlik 0.45 m, Ø0.38 m, dingil/iz 0.79/0.41, M5-verimli 15:1, 237 Wh, sensör 1.9 m/64° h=0.11, 20.7 kg, 1312 € |
| [pareto-1](D/pareto-1_body_70006/report.md) | body | 70006 | 1.00 | 5.5 | 41 | 6.8 | 497 | 0.27×0.40 m, dış genişlik 0.55 m, Ø0.14 m, dingil/iz 0.21/0.51, M2-orta 20:1, 90 Wh, sensör 2.4 m/133° h=0.02, 6.8 kg, 497 € |
| [en-başarısız-optimize](D/en-başarısız-optimize_coevo_70007/report.md) | coevo | 70007 | 0.00 | — | 1392 | 15.7 | 1241 | 0.53×0.80 m, dış genişlik 0.99 m, Ø0.20 m, dingil/iz 0.26/0.92, M5-verimli 27:1, 72 Wh, sensör 3.9 m/41° h=0.38, 15.7 kg, 1241 € |
| [en-başarısız](D/en-başarısız_random_70003/report.md) | random | 70003 | 0.00 | — | 3017 | 51.1 | 1650 | 0.74×0.44 m, dış genişlik 0.72 m, Ø0.48 m, dingil/iz 0.57/0.61, M5-verimli 70:1, 422 Wh, sensör 7.0 m/135° h=0.16, 51.1 kg, 1650 € |
| [referans](D/referans/report.md) | ref | — | 0.95 | 6.5 | 101 | 11.2 | 579 | 0.60×0.40 m, dış genişlik 0.58 m, Ø0.20 m, dingil/iz 0.40/0.52, M2-orta 30:1, 150 Wh, sensör 4.0 m/120° h=0.15, 11.2 kg, 579 € |
| [tarım-benzeri](D/tarım-benzeri/report.md) | ref | — | 0.05 | 17.8 | 13384 | 48.8 | 1574 | 1.00×0.70 m, dış genişlik 1.07 m, Ø0.40 m, dingil/iz 0.75/0.95, M4-güçlü 60:1, 500 Wh, sensör 6.0 m/180° h=0.30, 48.8 kg, 1574 € |

