# AETHER — Yapay Yaşam Laboratuvarı

Kişisel araştırma ve öğrenme projesi: yapay zekâ, matematik, evrimsel
algoritmalar ve robotik.

| Sürüm | Konu | Durum |
|---|---|---|
| V0.1 — Origin of Life | Deterministik 2B dünya, enerji ekonomisi, kural tabanlı canlılar | ✓ (`git tag v0.1`) |
| V0.2 — The First Brain | Üç beyin, enerji muhasebesi, evrim stratejisiyle öğrenme, Brain Inspector, karşılaştırmalı deneyler | ✓ (`git tag v0.2`) |
| V0.3 — Genesis | Bireysel genomlar, enerji maliyetli üreme, doğal seçilim, soy ağacı, Evolution Inspector | ✓ (`git tag v0.3`) |
| V0.4 — Civilization | İletişim, hafıza (Elman RNN), enerji paylaşımı, yaşlanma, sosyal ağ analizi, Civilization Inspector | ✓ (`git tag v0.4`) |
| **V0.5 — Morphogenesis** | MuJoCo'da gövde (morfoloji) ve sinir ağı kontrolcünün birlikte evrimsel optimizasyonu, fizik doğrulaması, NSGA-II, Morphogenesis Studio, MJCF/URDF dışa aktarma | ✓ (değerlendirme bekliyor) |
| V0.6 — Embodiment | ROS 2 / Gazebo, Sim2Real, gömülü inference | ⏸ |

Tam program, kurallar ve sürüm kapısı: **[docs/ROADMAP.md](docs/ROADMAP.md)**

**V0.5 araştırma sorusu:** Mekanik tasarım ve sinir ağı kontrol politikasının birlikte
evrimleşmesi, farklı çevre koşullarına uyum sağlayan robotlar üretebilir mi?
**Kısa cevap: kısmen.** Ortama özgü morfolojiler çıktı: engebede büyük tekerlek, koridorda
dar gövde, eğimde yüksek özgül tork. Ama tasarımlar mühendislik referansını genel olarak
geçemedi: engebede daha iyi, koridorda daha kötü. Optimum kısıt sınırında oturduğu için
güvenlik marjı ve üretim toleransı zayıf.
→ **[docs/V0.5_RAPOR.md](docs/V0.5_RAPOR.md)**

Önceki sorular: V0.4 (iletişim ve paylaşım iş birliği üretir mi?) → [docs/V0.4_RAPOR.md](docs/V0.4_RAPOR.md) ·
V0.3 (kısıtlama korunur mu?) → [docs/V0.3_RAPOR.md](docs/V0.3_RAPOR.md) ·
V0.2 (israfı öğrenebilirler mi?) → [docs/V0.2_RAPOR.md](docs/V0.2_RAPOR.md)

## Hızlı başlangıç

```bash
cd ~/aether_lab
./run.sh                                  # görsel simülasyon (Instinct, seed 42)
./run.sh --brain logic --hunger 0.6       # açlık eşikli kural beyni
./run.sh --brain neural                   # eğitilmiş sinir ağı (models/neural_v02.npz)
./run.sh --evo A-v --seed 30000           # V0.3 ekosistem: bireysel genomlar, üreme, evrim
./run.sh --evo B                          # stratejilerin rekabeti (instinct / logic / neural)
./run.sh --evo P-yama                     # bölgesel besin yoğunluğu (F: ısı haritası)
./run.sh --civ F-V04                      # V0.4 sandbox: RNN + iletişim + paylaşım (G ×2: Civilization Inspector)
./run.sh --civ SIGNALER                   # sabit anlamlı besin çağrısı (pozitif kontrol)
./run.sh studio                           # V0.5 Morphogenesis Studio (referans robotlar)
./run.sh studio --run results/v0.5/main/runs/body_D_70000_nsga2_6000.json   # evrimleşmiş bir koşu
./test.sh                                 # tüm testler
```

| Komut | Ne yapar |
|---|---|
| `./run.sh --headless --brain neural --steps 27000` | Pencere açmadan 900 s koşu ve özet |
| `./run.sh train --run-seed 3 --out runs/train/benim` | NeuralBrain'i sıfırdan eğit (~15 dk) |
| `./run.sh compare --out results/benim` | Üç beyni 30 test seed'inde karşılaştır (CSV, JSON, grafik) |
| `./run.sh evolve --exp A --seeds 10 --duration 3600 --out results/benim_evo` | V0.3 evrim deneyi (gruplar: `A`, `B`, `C`, `D`, `K`, `T`, `main`) |
| `./run.sh evolve-run --condition A-v --duration 14400 --checkpoint-every 600 --out runs/evo/uzun` | Uzun evrim koşusu, periyodik checkpoint |
| `./run.sh evolve-run --resume runs/evo/uzun/checkpoint.pkl --duration 28800 --out runs/evo/uzun` | Kaldığı yerden devam |
| `./scripts/v03_run_main.sh` ve `.venv/bin/python scripts/v03_analysis.py` | V0.3 raporunu yeniden üret (~2,5 saat, 16 iş parçacığı) |
| `./run.sh civ --exp A --seeds 10 --duration 3600 --out results/benim_civ` | V0.4 deney grubu (`AG`, `A`, `B`, `C`, `D`, `F`, `S`, `main`, `pilot`) |
| `./run.sh civ --invasion --conditions FULL --seeds 10 --duration 3600 --out results/benim_E` | Deney E: bedavacı istilası |
| `./scripts/v04_run_main.sh` ve `.venv/bin/python scripts/v04_analysis.py` | V0.4 raporunu yeniden üret (~5 saat, 16 iş parçacığı) |
| `.venv/bin/python scripts/v04_performance.py` | N = 30…1 000 performans (makine boşken) |
| `./run.sh morph --exp main --workers 14` | V0.5 ana deneyleri (kollar × ortamlar × seed'ler); `--exp pilot`, `--exp slopes` |
| `./scripts/v05_run_main.sh` | V0.5 raporunu yeniden üret: ana + eğim + doğrulama + performans + analiz (~10 saat, 14 süreç) |
| `.venv/bin/python scripts/v05_physics_validation.py` | Fizik doğrulaması (analitik ↔ MuJoCo, 43 kontrol, ~10 s) |
| `.venv/bin/python scripts/v05_engine_eval.py --gazebo` | MuJoCo / PyBullet / Gazebo karşılaştırması |
| `.venv/bin/python scripts/v05_performance.py` | CPU ölçekleme ve GPU (MuJoCo Warp) ölçümü (makine boşken); `--gpu-only` yalnız GPU bölümünü yeniler |
| `.venv/bin/python scripts/v05_export_designs.py` | Seçilen tasarımları dışa aktar (JSON, MJCF, URDF taslağı, STL, BOM, rapor) |
| `.venv/bin/python scripts/v05_posthoc.py` | Sonradan analizler: hız sınırı ayrıştırması, arşiv hiperhacmi (karar kuralı değil; ~20 dk) |
| `.venv/bin/python scripts/v05_manufacturability.py` | Standart değerlere yuvarlayıp yeniden değerlendir (~2 dk, 14 süreç) |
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
| **`G`** (ekosistem) | sağ sütun: Brain Inspector ↔ Evolution Inspector |
| **`L`** / **`F`** (ekosistem) | soy renkleri ↔ enerji renkleri / besin yoğunluğu ısı haritası |
| **`1`–`8`** (ekosistem) | mutasyon p, σ, besin λ, üreme eşiği −/+ (her müdahale zaman damgalı olay günlüğüne yazılır) |
| **`G`** (medeniyet) | beyin → evrim → medeniyet görünümü |
| **`I` · `9`/`0` · `M` · `[`/`]` · `Y`** (medeniyet) | iletişim açık/kapalı/karışık · gürültü −/+ · hafıza sıfırla · paylaşım verimi η −/+ · bolluk–kıtlık döngüsü (hepsi günlüğe yazılır, `replay_civ` ile yeniden oynatılır) |
| **`C` · `K` · `X`** (medeniyet) | bağlantılar · renk (soy/topluluk/enerji) · grup filtresi (yalnızca görünüm) |

**Brain Inspector** (sağ sütun): görüş konisi ve algılanan besin/komşu
(dünyada), sinir ağı topolojisi ve gerçek zamanlı aktivasyonlar (düğümün
üstüne gel → değer ve en güçlü ağırlıklar), kural beyinlerinde etkin karar
dalı, itki/dönüş/yeme kararı, enerji geçmişi, öğrenme skoru.

### Morphogenesis Studio (`./run.sh studio`)

| Tuş | İşlev |
|---|---|
| `SPACE` / `R` | duraklat / bölümü baştan başlat |
| `N` / `B` | sonraki / önceki değerlendirme parkuru |
| `E` | ortam: A → B → C10 → C20 → C30 → D |
| `←` / `→` | tasarım seç (en iyi + son popülasyon + referanslar) |
| `M` | manuel sürüş (ok tuşları) ↔ kontrolcü |
| `1`–`5` | panel: genom · Pareto (tıkla, seç) · soy ağacı · karşılaştır · kayıtlar |
| `C` / `P` | ikinci tasarımı yan yana koş / ebeveyni karşılaştır |
| `S` | bölüm kaydını `runs/studio/` altına kaydet; kayıtlar panelinde `ENTER` oynatır, `,` `.` kare atlar |
| `L` / `K` / `G` | sensör ışınları / temas noktaları ve kuvvetleri / ağırlık merkezi |
| `+` / `−` | simülasyon hızı · fare: sürükle döndür, tekerlek yakınlaş |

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
| `aether/genome.py` | V0.3 genom: düzen, kopya, mutasyon, kurucular, fiziksel genler, JSON |
| `aether/ecosystem.py` | V0.3 `EvoWorld`: kimlik ve soy kaydı, üreme, olay günlüğü, müdahale, checkpoint |
| `aether/evolution_stats.py` | Kısıtlama indeksi, çeşitlilik, Shannon, Gini, Wilson, Price |
| `aether/viz/evolution.py` | Evolution Inspector ve ekosistem paneli |
| `aether/experiments/evo_batch.py` | V0.3 deney koşulları ve toplu koşucu |
| `aether/civilization.py` | V0.4 `CivWorld`: yaşlanma, iletişim, paylaşım, senaryolar, sandbox |
| `aether/comm.py`, `sharing.py`, `aging.py`, `spatial.py` | İletişim kanalı, enerji paylaşımı, Gompertz yaşlanması, KD-ağacı |
| `aether/brain/social.py` | FF / Elman RNN sosyal ağlar, signaler ve bedavacı türleri |
| `aether/social_graph.py` | Sosyal ağ ölçümleri, boş modeller, karşılıklı bilgi |
| `aether/viz/civilization.py` | Civilization Inspector |
| `aether/experiments/civ_batch.py` | V0.4 koşulları, fork müdahaleleri, Deney E |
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
| [docs/V0.3_TEKNIK_KARAR.md](docs/V0.3_TEKNIK_KARAR.md) | V0.3 ön kayıt: hipotezler, ekoloji modeli, deney tasarımı, kabul kriterleri, Ek A (pilot) |
| [docs/MATEMATIK_V03.md](docs/MATEMATIK_V03.md) | Bernoulli/Gauss, mutasyon, Price denklemi, doğal/yapay seçilim, popülasyon dinamiği, Shannon, çeşitlilik, evrimsel oyun teorisi, genotip/fenotip |
| [docs/V0.3_RAPOR.md](docs/V0.3_RAPOR.md) | V0.3 deney raporu |
| [docs/V0.3_GOREVLER.md](docs/V0.3_GOREVLER.md) | V0.3 görevleri: mutasyon, çeşitlilik, soy ağacı (`exercises/v03/`) + 3 bilimsel deney |
| [docs/V0.4_TEKNIK_KARAR.md](docs/V0.4_TEKNIK_KARAR.md) | V0.4 ön kayıt (bölüm bölüm, deneylerden önce): hipotezler, karar kuralları, pilot |
| [docs/MATEMATIK_V04.md](docs/MATEMATIK_V04.md) | RNN, POMDP, entropi, karşılıklı bilgi, oyun teorisi, Hamilton, sosyal ağlar, graf teorisi, çoklu ajan |
| [docs/V0.4_RAPOR.md](docs/V0.4_RAPOR.md) | V0.4 deney raporu |
| [docs/V0.4_GOREVLER.md](docs/V0.4_GOREVLER.md) | V0.4 görevleri: RNN, karşılıklı bilgi, karşılıklılık (`exercises/v04/`) + 3 bilimsel deney |
| [docs/V0.5_TEKNIK_KARAR.md](docs/V0.5_TEKNIK_KARAR.md) | V0.5: fizik motoru kararı, genom, uygulanabilirlik, ön kayıt (§9), pilot (Ek A) |
| [docs/V0.5_FIZIK_DOGRULAMA.md](docs/V0.5_FIZIK_DOGRULAMA.md) | Fizik doğrulaması: protokol (ölçümden önce), sonuçlar, protokol değişiklikleri |
| [docs/MATEMATIK_V05.md](docs/MATEMATIK_V05.md) | Rijit cisim, diferansiyel sürüş, Newton–Euler, atalet, sürtünme ve çekiş, devrilme, DC motor, enerji, Pareto, NSGA-II |
| [docs/V0.5_RAPOR.md](docs/V0.5_RAPOR.md) | V0.5 deney raporu |
| [docs/V0.5_GOREVLER.md](docs/V0.5_GOREVLER.md) | V0.5 görevleri: eğimde tork ve çekiş, ağırlık merkezi ve devrilme, Pareto sıralama (`exercises/v05/`) + 3 bilimsel deney |
| [docs/HATA_KAYDI.md](docs/HATA_KAYDI.md) | Sürümler boyunca hata ve düzeltme kaydı |

## Öğrenme görevleri

```bash
./test.sh exercises/v02 -v     # başlangıçta 25 test kırmızı; fonksiyonları sen yazınca yeşile döner
./test.sh exercises/v03 -v     # V0.3: 16 test
./test.sh exercises/v04 -v     # V0.4: 16 test
./test.sh exercises/v05 -v     # V0.5: 14 test
```

Görev testleri ana pakete dahil değil: `./test.sh` (argümansız) her zaman V0.1–V0.5 testlerini çalıştırır.

## Ortam

- Python 3.12 (sistem). `.venv`, `--system-site-packages` ile oluşturuldu:
  NumPy, pytest ve matplotlib (yalnızca rapor grafikleri için) sistemden;
  venv'e yalnızca `pygame` kurulu. V0.2 yeni bağımlılık eklemedi.
- V0.5 venv'e sabit sürümle `mujoco==3.17.0` ve (yalnız motor karşılaştırması için) `pybullet==3.2.7`
  ekledi (`requirements.txt`). Var olan bir venv için: `.venv/bin/pip install -r requirements.txt`.
  İsteğe bağlı GPU ölçümü: `requirements-gpu.txt` (`mujoco-warp`, `warp-lang`; ana boru hattı GPU kullanmaz).
- Studio'nun 3B görünümü MuJoCo'nun ekran dışı çizicisini GLFW ile kullanır (`MUJOCO_GL=glfw`).
- Ortamı sıfırlamak için: `rm -rf .venv && ./run.sh`

## Lisans

[MIT](LICENSE). Ham koşu dosyaları (`results/**/runs/`) depoya dahil değildir; raporlardaki
komutlarla yeniden üretilebilir.
