# Değişiklik Günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) esinlidir;
sürümler [Semantik Sürümleme](https://semver.org/lang/tr/) izler (0.x: araştırma sürümleri).

## [0.2.0] — 2026-11-30 — The First Brain

*Yerel commit ve `v0.2` tag'i kullanıcı onayı bekliyor.*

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
