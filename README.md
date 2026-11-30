# AETHER — Yapay Yaşam Laboratuvarı

Kişisel araştırma ve öğrenme projesi: yapay zekâ, matematik, evrimsel
algoritmalar ve robotik.

| Sürüm | Konu | Durum |
|---|---|---|
| V0.1 — Origin of Life | Deterministik 2B dünya, enerji ekonomisi, kural tabanlı canlılar | ✓ (`git tag v0.1`) |
| **V0.2 — The First Brain** | Üç beyin, enerji muhasebesi, evrim stratejisiyle öğrenme, Brain Inspector, karşılaştırmalı deneyler | ✓ (commit bekliyor) |
| V0.3 — Genesis | Genom, üreme, mutasyon, doğal seçilim, soy ağacı | ⏸ onay bekliyor |
| V0.4 — Civilization | İletişim, hafıza, iş birliği, çoklu ajan öğrenmesi | ⏸ |
| V0.5 — Morphogenesis | Gövde ve beynin birlikte evrimi | ⏸ |
| V0.6 — Embodiment | ROS 2 / Gazebo, Sim2Real, gömülü inference | ⏸ |

Tam program, kurallar ve sürüm kapısı: **[docs/ROADMAP.md](docs/ROADMAP.md)**

**V0.2 araştırma sorusu:** Canlılar, kendilerine açıkça "yalnızca açken
beslen" kuralı verilmeden, deneyim yoluyla enerji israfını azaltmayı
öğrenebilir mi? → Cevap ve kanıtlar: **[docs/V0.2_RAPOR.md](docs/V0.2_RAPOR.md)**

## Hızlı başlangıç

```bash
cd ~/aether_lab
./run.sh                                  # görsel simülasyon (Instinct, seed 42)
./run.sh --brain logic --hunger 0.6       # açlık eşikli kural beyni
./run.sh --brain neural                   # eğitilmiş sinir ağı (models/neural_v02.npz)
./test.sh                                 # tüm testler
```

| Komut | Ne yapar |
|---|---|
| `./run.sh --headless --brain neural --steps 27000` | Pencere açmadan 900 s koşu ve özet |
| `./run.sh train --run-seed 3 --out runs/train/benim` | NeuralBrain'i sıfırdan eğit (~15 dk) |
| `./run.sh compare --out results/benim` | Üç beyni 30 test seed'inde karşılaştır (CSV, JSON, grafik) |
| `.venv/bin/python -m aether.experiments.probe --model models/neural_v02.npz --out results/probe` | Yeme kararı enerjiye bağlı mı? |
| `.venv/bin/python scripts/v02_logic_sweep.py` | LogicBrain eşik taraması |
| `./scripts/v02_train_main.sh`, `./scripts/v02_train_ablation.sh` | Rapordaki eğitimleri birebir yeniden üret |

## Kontroller

| Tuş | İşlev |
|---|---|
| `SPACE` | duraklat / devam |
| `↑` / `↓` | hız: 0.25× … 64× |
| `→` | tek adım (duraklatılmışken) |
| `R` / `N` | aynı seed ile yeniden başlat / yeni seed |
| **`B`** | beyin değiştir: Instinct → Logic → Neural (aynı seed, eşdeğer başlangıç) |
| sol tık / **`TAB`** | canlı seç / sonraki canlı → Brain Inspector |
| `V` | tüm görüş konileri |
| `S` | `runs/` altına CSV + ekran görüntüsü + config.json |
| `H` | yardım · `Q`/`ESC` çıkış |

**Brain Inspector** (sağ sütun): görüş konisi ve algılanan besin/komşu
(dünyada), sinir ağı topolojisi ve gerçek zamanlı aktivasyonlar (düğümün
üstüne gel → değer ve en güçlü ağırlıklar), kural beyinlerinde etkin karar
dalı, itki/dönüş/yeme kararı, enerji geçmişi, öğrenme skoru.

## Mimari

```
                   ┌──────────────────── World.step() ────────────────────┐
 durum ──► sense() ──► Perception ──► brain.act() ──► Action(itki, dönüş, ye)
   ▲                                   │                     │
   │                      Instinct · Logic · Neural          ▼
   │   food.spawn ◄─ deaths ◄─ metabolism ◄─ consume_food(temas ∧ ye) ◄─ physics
   │                    └────────── EnergyLedger (yalnızca gözlem) ──────────┘
   └──────────────────────────────────────────────────────────────────────────

 aether/learning/   es.py (simülasyonu bilmez) · train.py · fitness.py · seeds.py
 aether/experiments/ metrics · stats · batch · plots · probe
 aether/viz/        renderer · inspector · charts  (durumu yalnızca OKUR — testli)
```

| Dosya | Sorumluluk |
|---|---|
| `aether/brain/` | `Brain` arayüzü, `InstinctBrain` (V0.1, bit düzeyinde aynı), `LogicBrain`, `NeuralBrain` (6-8-3) |
| `aether/ledger.py` | Enerji/besin muhasebesi: brüt, israf, faydalı, bazal, hareket, eksi bakiye |
| `aether/learning/` | OpenAI-ES, eğitim döngüsü, train/val/test seed ayrımı |
| `aether/experiments/` | Ölçümler, t-güven aralıkları, eşleştirilmiş fark, toplu koşucu, grafikler, ağ yoklaması |
| `aether/viz/inspector.py` | Brain Inspector |
| `models/neural_v02.npz` | Seçilen NeuralBrain (doğrulama seed'leriyle seçildi) |
| `results/v0.2/` | Rapordaki tüm ham sonuçlar (CSV, JSON) ve grafikler |

## Belgeler

**Program:** [ROADMAP](docs/ROADMAP.md) · [ARCHITECTURE](docs/ARCHITECTURE.md) ·
[RESEARCH_QUESTIONS](docs/RESEARCH_QUESTIONS.md) · [EXPERIMENT_PROTOCOL](docs/EXPERIMENT_PROTOCOL.md) ·
[LEARNING_JOURNAL](docs/LEARNING_JOURNAL.md) · [CHANGELOG](CHANGELOG.md)

**Sürüm belgeleri:**

| Belge | İçerik |
|---|---|
| [docs/V0.1_RAPOR.md](docs/V0.1_RAPOR.md), [docs/V0.1_TEKNIK_KARAR.md](docs/V0.1_TEKNIK_KARAR.md) | V0.1 raporu ve karar kaydı (geriye dönük) |
| [docs/MATEMATIK.md](docs/MATEMATIK.md) | V0.1: entegrasyon, kinematik, OU süreci, çarpışma, Poisson, Kaplan–Meier |
| [docs/MATEMATIK_V02.md](docs/MATEMATIK_V02.md) | V0.2: enerji korunumu, israfsız eşik, MLP, girdi kodlaması (afin eşdeğerlik), ES türetmesi, RMST, istatistik |
| [docs/V0.2_TEKNIK_KARAR.md](docs/V0.2_TEKNIK_KARAR.md) | ES mi RL mi? Fitness tasarımı ve ödül hackleme analizi, önceden tanımlı başarı ölçütleri |
| [docs/V0.2_RAPOR.md](docs/V0.2_RAPOR.md) | Deney raporu, araştırma sorusunun cevabı, bilinen eksikler, senin yapabileceğin deneyler |
| [docs/V0.2_GOREVLER.md](docs/V0.2_GOREVLER.md) | **Öğrenme görevleri:** 3 mühendislik problemi (`exercises/v02/`, testli) + 3 bilimsel deney |

## Öğrenme görevleri

```bash
./test.sh exercises/v02 -v     # başlangıçta 25 test kırmızı; fonksiyonları sen yazınca yeşile döner
```

Görev testleri ana pakete dahil değil: `./test.sh` (argümansız) her zaman V0.1 + V0.2 testlerini çalıştırır.

## Ortam

- Python 3.12 (sistem). `.venv`, `--system-site-packages` ile oluşturuldu:
  NumPy, pytest ve matplotlib (yalnızca rapor grafikleri için) sistemden;
  venv'e yalnızca `pygame` kurulu. V0.2 yeni bağımlılık eklemedi.
- Ortamı sıfırlamak için: `rm -rf .venv && ./run.sh`
