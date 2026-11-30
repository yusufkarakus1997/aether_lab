# Değişiklik Günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) esinlidir;
sürümler [Semantik Sürümleme](https://semver.org/lang/tr/) izler (0.x: araştırma sürümleri).

## [0.3.0] — 2026-11-30 — Genesis

*Yerel commit ve tag `v0.3`; bildirilen sonuçları ve bilinen sınırlamalarıyla kabul edildi.*

### Eklendi
- **Genom** (`aether/genome.py`): düzen (83 beyin geni + Logic θ + isteğe bağlı
  algılama/motor/metabolizma genleri), kopya semantiği, Bernoulli maskeli Gauss
  mutasyonu, kurucu üretimi, JSON serileştirme, maliyetli fiziksel fenotip.
- **Ekosistem** (`aether/ecosystem.py`): `EvoWorld` (World'ün alt sınıfı);
  kalıcı kimlik ve soy kaydı (`Registry`); eşeysiz, enerji maliyetli üreme;
  olgunluk yaşı ve bekleme süresi; kapasite; yok oluşun kaydı (canlı
  eklenmez); zaman damgalı olay günlüğü; müdahale (`intervene`) ve yeniden
  oynatma (`replay`); checkpoint ve devam; `spawn(5)` RNG akışları.
- `GenomeBrain`: slot başına tür, θ ve ağırlık; toplu ileri yayılım.
- Bölgesel besin (`PatchFoodField`) ve yoğunluk ızgarası.
- Popülasyon genetiği ölçümleri (`aether/evolution_stats.py`): kısıtlama
  indeksi RI, ER, RMS çeşitlilik, Shannon, etkin sayı, Gini, Wilson, Price,
  Spearman.
- **Evolution Inspector** ve ekosistem paneli: soy renkleri, ısı haritası,
  nesil dağılımı, genom karşılaştırması (mutasyonlar işaretli), tıklanabilir
  ata zinciri ve soy ağacı, enerji/üreme geçmişi, 1–8 tuşlarıyla müdahale.
  Brain Inspector her canlının kendi beynini gösterir.
- CLI: `--evo KOŞUL` (arayüz), `evolve` (toplu deney), `evolve-run` (uzun
  koşu, checkpoint/devam).
- Deney altyapısı: `evo_batch` (koşullar A–D, kapasite, yama), `evo_plots`,
  `scripts/v03_*` (kalibrasyon, Deney E, ana koşu, analiz, performans).
- Belgeler: `V0.3_TEKNIK_KARAR.md` (ön kayıt + Ek A), `MATEMATIK_V03.md`,
  `V0.3_RAPOR.md`, `V0.3_GOREVLER.md`; `exercises/v03/` (16 test).
- Keşif koşulları `T-dusuk/T-orta/T-yuksek` (fiziksel genler açık) ve
  `K-60-bol` (bağlayıcı kapasite); ikisi de önceden kayıtlı değil. Soy payı
  ölçümü (`top_lineage_share`).
- Analiz: mutasyon-yalnız (nötr) RI modeli, hız plastisite kontrolü,
  evrim − evrimsiz kontrol karşılaştırması (hepsi "sonradan" etiketli).
- 43 yeni test (toplam 173); V0.2 sonuç regresyon testi.

### Düzeltildi (ana deneylerden önce)
- Ekosistem modunda Brain Inspector slot numarasını ve slotun **birikimli**
  defterini (aynı slotu daha önce kullanmış ölü bireyler dahil) gösteriyordu.
  Artık kalıcı birey kimliği, yalnızca bireyin kendi ömrüne ait yeme/israf/
  hareket değerleri ve doğumdan itibaren enerji grafiği gösteriliyor (testli).
- Fiziksel genler: bütün genler −1 iken bazal maliyet 0,005·c₀'a iniyordu
  (neredeyse bedava yaşam). Taban c₀·e⁻¹ yapıldı (testli). Ana deneylerde
  fiziksel genler kapalı olduğundan ana sonuçları etkilemez.

### Değişti
- `sense()` yalnızca yaşayanlar için hesaplıyor (ölçüm sonrası optimizasyon;
  sonuçlar bit düzeyinde aynı, golden testler doğruluyor).
- `World.step` sonunda `_post_step` kancası (World'de boş).
- `EnergyLedger`: `repro_cost` terimi (V0.2'de 0).
- `Population`: isteğe bağlı bireysel özellik dizileri (varsayılan `None`).
- Kural beyinleri: `speed_scale` (Deney E; varsayılan 1, V0.1 yolu).

### Korunan
- V0.1 ve V0.2 davranışı bit düzeyinde aynı; 130 önceki test değiştirilmeden
  geçiyor; kayıtlı bir V0.2 test koşusu birebir yeniden üretiliyor.

## [0.2.0] — 2026-11-30 — The First Brain

*Yerel commit `273773b` ve tag `v0.2`.*

### Eklendi
- **Beyin arayüzü** `act(perception, pop) → Action(thrust, turn, eat)` ve üç
  beyin: `InstinctBrain` (V0.1), `LogicBrain` (açlık eşiği θ), `NeuralBrain`
  (6-8-3 MLP, 83 parametre).
- Beynin **yeme kararı**. Yeme yalnızca fiziksel temas varken gerçekleşir.
- **Enerji muhasebesi** (`aether/ledger.py`): brüt, israf, faydalı, bazal,
  hareket ve eksi bakiye. Korunum testli.
- **Öğrenme katmanı** (`aether/learning/`): OpenAI-ES (zıt çiftler, sıra
  dönüşümü, Adam), RMST fitness'ı, eğitim/doğrulama/test seed ayrımı,
  deterministik paralel eğitim, `--init` ile ince ayar.
- **Deney katmanı** (`aether/experiments/`): ölçümler, t-güven aralıkları,
  eşleştirilmiş fark, toplu koşucu (`./run.sh compare`), grafikler, ağ yoklaması.
- **Brain Inspector**: sinir ağı topolojisi ve canlı aktivasyonlar, düğüm
  tooltip'i, kural beyinleri için karar akışı, karar çubukları, enerji geçmişi,
  öğrenme skoru.
- Arayüz: üç sütunlu yerleşim, `B` (beyin değiştir), `TAB` (canlı seç),
  ekrana göre ölçekleme.
- CLI: `--brain`, `--hunger`, `--weights`; `train` ve `compare` alt komutları.
- Modeller (`models/`), sonuçlar (`results/v0.2/`), yeniden üretim betikleri (`scripts/`).
- Belgeler: `MATEMATIK_V02.md`, `V0.2_TEKNIK_KARAR.md`, `V0.2_RAPOR.md`,
  `V0.2_GOREVLER.md`; program belgeleri `ROADMAP.md`, `ARCHITECTURE.md`,
  `RESEARCH_QUESTIONS.md`, `EXPERIMENT_PROTOCOL.md`, `LEARNING_JOURNAL.md`;
  geriye dönük `V0.1_RAPOR.md` ve `V0.1_TEKNIK_KARAR.md`.
- Öğrenme görevleri: `exercises/v02/` (3 mühendislik problemi, ana test
  paketine dahil değil).
- 64 yeni test (toplam 130), V0.1 golden regresyon verisi dahil.

### Değişti
- `aether/brain.py` → `aether/brain/instinct.py` paketi (`RuleBrain` adı korunuyor).
- `World(cfg, brain=None)`: beyin fabrikası parametresi. Varsayılan Instinct.
- `consume_food`, `apply_metabolism`, `apply_deaths`: isteğe bağlı `eat_mask`
  ve `ledger` parametreleri (geriye uyumlu).
- `StatsRecorder`: muhasebe serileri ve enerji izi. `to_csv` varsayılanı V0.1
  sütunlarıyla aynı.
- `SimConfig.hunger_threshold` eklendi (yalnızca LogicBrain kullanır).

### Korunan
- V0.1 davranışı bit düzeyinde aynı (`tests/test_v01_regression.py`).
- 66 V0.1 testi değiştirilmeden geçiyor.

## [0.1.0] — 2026-11-30 — Origin of Life

### Eklendi
- Deterministik 2B dünya: tek tekerlek kinematiği, yarı-örtük Euler, duvar ve
  canlı çarpışmaları (konum projeksiyonu).
- Enerji ve metabolizma (c₀ + c₁v²), doyumlu Poisson besin, görüş konisi algısı.
- Kural tabanlı beyin (OU gezinme, P-kontrol, kaçınma).
- Kaplan–Meier, istatistik kaydı, Pygame arayüzü (hız, duraklatma, yeniden
  başlatma, grafikler, canlı seçimi).
- `run.sh`, `test.sh`, 66 test, `docs/MATEMATIK.md`.
