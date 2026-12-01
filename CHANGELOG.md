# Değişiklik Günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) esinlidir;
sürümler [Semantik Sürümleme](https://semver.org/lang/tr/) izler (0.x: araştırma sürümleri).

## [0.5.0] — 2026-12-01 — Morphogenesis

*Yerel commit ve `v0.5` tag'i kullanıcı değerlendirmesinden sonra. V0.4 commit'i `cb659c1`, tag `v0.4`.*

### Eklendi
- **Robot tasarım modülü** `aether/morpho/` (V0.1–V0.4 ekosisteminden bağımsız), fizik motoru
  **MuJoCo 3.17.0** (motor karşılaştırması: MuJoCo, PyBullet 3.2.7, Gazebo Harmonic;
  `scripts/v05_engine_eval.py`).
- **Morfoloji genomu** (`genome.py`): 15 gen (şasi, dingil, iz, tekerlek, motor seçimi,
  redüksiyon, batarya, bileşen yerleşimi, sensör konumu/menzili/açısı); kod çözme, mutasyon,
  çaprazlama, soy (`Lineage`), JSON şeması `aether.morph/1`.
- **Fiziksel gövde** (`body.py`): bileşenlerden kütle, ağırlık merkezi, atalet (paralel eksen;
  MuJoCo derlemesiyle 10⁻⁹ eşit), statik devrilme açıları, aks yükleri, 10 statik kısıt.
- **Varsayımsal bileşen kataloğu** (`catalog.py`): 5 DC motor, dişli kademeleri, Li-ion batarya,
  sensör, malzeme; motor torku ve hızı aynı (V, R, k)'dan.
- **Motor ve enerji** (`motor.py`): DC motor + dişli (MuJoCo afin aktüatör, örtük), akım sınırı,
  batarya akım sınırlayıcı, birinci dereceden motor ısıl modeli, kapanan enerji defteri (sürücü,
  bakır, elektromekanik, fren).
- **Test dünyaları** (`worlds.py`): A düz, B engebeli (yükseklik alanı + basamaklar), C eğim
  (0–30°), D dar koridor (rota izleme + engeller); ayrık eğitim/değerlendirme parkurları; model
  bozulmaları (kütle, sürtünme, verim, gürültü, gecikme).
- **Bölüm koşucusu** (`sim.py`): ölçütler (başarı, süre, J/m, devrilme, kayma, çarpışma),
  takılma, sayısal anomali, güvenlik hız sınırı; görev başarısızlığı ile kısıt ihlali ayrı.
- **Kontrolcüler** (`control.py`): ortak G/Ç anlamlı sinir ağı (14-12-2) ve klasik "boşluğu izle"
  kontrolcüsü.
- **Fizik doğrulaması** (`validation.py`, `scripts/v05_physics_validation.py`): 43 kontrol,
  protokol ölçümden önce; bağımsız yarı-statik ve zaman alanı kızaklı dönüş modelleri.
- **Optimizasyon** (`pareto.py`, `optim.py`): NSGA-II (kısıtlı baskınlık, SBX, polinom mutasyonu),
  OpenAI-ES sarmalayıcısı, rastgele arama; kollar brain/body/coevo/coevo_classic/random; eşit bölüm
  bütçesi; checkpoint'ten devam.
- **Deneyler** (`aether/experiments/morph_batch.py`, `./run.sh morph`, `scripts/v05_*`): pilot, ana,
  eğim taraması; ev, aktarım ve dayanıklılık değerlendirmesi; ön kayıtlı analiz.
- **Morphogenesis Studio** (`aether/viz/studio.py`, `./run.sh studio`): 3B görünüm, telemetri,
  genom, Pareto, soy ağacı, yan yana karşılaştırma, kayıt ve yeniden oynatma, manuel sürüş.
- **Dışa aktarma** (`export.py`, `scripts/v05_export_designs.py`): genom JSON, MJCF, URDF taslağı
  (ROS 2 `check_urdf` geçerli), STL, BOM, kontrolcü ağırlıkları, tasarım raporu.
- **Belgeler:** V0.5_TEKNIK_KARAR (karar + ön kayıt), V0.5_FIZIK_DOGRULAMA, MATEMATIK_V05,
  V0.5_GOREVLER, V0.5_RAPOR, HATA_KAYDI.
- **Öğrenme görevleri** `exercises/v05/` (14 test, başlangıçta kırmızı).
- 5 yeni test dosyası (`tests/test_morpho_*.py`, `test_aging_v05.py`, `test_e_metric_v04.py`).

### Değişti
- **Yaşlanma:** `AgingConfig.model` eklendi; "v0.5" adım kaymasını düzeltir. Varsayılan "v0.4"
  (V0.4 deneyleri bit düzeyinde aynı).
- MATEMATIK_V04 kaynakları Crossref, yayıncı ve Open Library ile doğrulandı. Singh ve ark. 1994
  düzeltildi, Hamilton 1970 eklendi, DOI'ler eklendi.
- `requirements.txt`: `mujoco==3.17.0`, `pybullet==3.2.7` (sabit). İsteğe bağlı
  `requirements-gpu.txt`.

### Düzeltildi
- V0.4 yaşlanma adım kayması (yeni modelde; HATA_KAYDI H-04-AG).
- V0.4 Deney E ölçütü kalıcı olarak belgelendi ve regresyon testiyle korundu (H-04-E).
- Dışa aktarma raporu, hiç başarılı parkuru olmayan tasarımda çöküyordu (`time_succ = null`).
  Rapor artık geçerli başarıyı ve ihlal türlerini de gösteriyor
  (test: `test_export_report_handles_no_success`).
- Performans betiğinin GPU bölümü 1 dünyada CUDA graph oluşturamıyordu (küçük temas
  tamponları). Ön ölçümdeki tampon boyutlarına dönüldü, `--gpu-only` eklendi; CPU sapması ve
  tekrar karşılaştırması graph'sız koşularla ölçülüyor.

### Sonuçlar (özet; ayrıntı V0.5_RAPOR)
- Ortama özgü morfolojiler: ön kayıtlı B1–B4'ün dördü de destekleniyor.
- Evrimsel tasarım mühendislik referansını genel olarak **geçemedi** (F1 sonuçsuz,
  −0,08): engebede daha iyi, koridorda daha kötü.
- Sonradan bulgu: optimum kısıt sınırında oturuyor. Açık çevrim hız kontrolünde güvenlik
  hız sınırı ayrık parkurlarda aşılıyor; standart değerlere yuvarlama performansı düşürüyor.
- Eğim taraması (0–30°): ön kayıtlı öngörü tutmadı. Referans 30°'de de 1,00; evrilen
  klasik gövdeler eğitim eğiminden düz zeminde hız sınırını aşıyor. Özgül tork eğimle artıyor.
- GPU (MuJoCo Warp, RTX 4060) kullanılmadı: 128 dünyada 225 bin dünya-adım/s, 14 CPU
  çekirdeğinin altında ve bit düzeyinde tekrarlanmıyor.
- Sonradan analiz betiği `scripts/v05_posthoc.py` (karar kuralı değil).

## [0.4.0] — 2026-12-01 — Civilization

*Yerel commit `cb659c1`, tag `v0.4` (V0.5'in başında, kullanıcı kabulünden sonra).*

### Eklendi
- **Yaşlanma** (`aether/aging.py`): Gompertz tehlike, adım başına kesin ölüm
  olasılığı, analitik doğrulama. Kapalıyken rastgele sayı çekmez.
- **İletişim** (`aether/comm.py`): 2 kanallı yerel sinyal, menzil, mesafe
  sönümü, alıcı gürültüsü, gecikme, paket kaybı, maliyet, "karıştırılmış"
  kontrol modu, ses yönü girdisi. Sinyallerin anlamı kodlanmadı.
- **Enerji paylaşımı** (`aether/sharing.py`): en yakın komşuya, ağın belirlediği
  miktarda, η kayıplı, kapasite sınırlı. Enerji yaratılamaz.
- **Sosyal beyinler** (`aether/brain/social.py`): FeedforwardSocialBrain ve
  RecurrentSocialBrain (Elman), parametre eşleştirilmiş FF12, V0.2 s2 gömmeli
  kurucular, sabit anlamlı "signaler" kontrol modeli, "cheater" stratejisi,
  SPI ve sinyal yoklamaları. Gizli durum kalıtılmaz.
- **CivWorld** (`aether/civilization.py`): çevre senaryoları (homojen, yamalar,
  hareketli yamalar, bolluk–kıtlık döngüsü, tehlikeli bölgeler), kontrollü
  koşu / sandbox ayrımı, yeniden oynatılabilir müdahaleler.
- **Sosyal ağ analizi** (`aether/social_graph.py`): zaman kutulu temas,
  iletişim ve paylaşım grafikleri; karşılıklılık, akış ayrıştırma, yoğunluk,
  Louvain toplulukları, mekânsal ve rastgele boş modeller, karşılıklı bilgi
  (Miller–Madow, G-testi).
- **KD-ağacı komşuluk araması** (`aether/spatial.py`,
  `SimConfig.neighbor_search`): tüm çiftlerle bit düzeyinde aynı sonuç;
  N = 1 000'de 5–8 kat hız.
- **Civilization Inspector** (`aether/viz/civilization.py`): iletişim
  bağlantıları, sinyal halkaları, paylaşım olayları, topluluk/soy renkleri ve
  filtreleri, hafıza aktivasyonları, sosyal ortaklar, sosyal ağ grafiği,
  karşılıklılık, sinyal bilgisi, kaynak zaman çizelgesi, canlı kontroller
  (I, 9/0, M, 5/6, [/], Y). `G` tuşu: beyin → evrim → medeniyet.
- Deneyler (`aether/experiments/civ_batch.py`, `civ_plots.py`): 21 koşul,
  koşu sonu "fork" müdahaleleri (kanal kesme, karıştırma, hafıza sıfırlama ve
  karıştırma, paylaşımı kapatma), Deney E bedavacı istilası.
  `./run.sh civ …`, `./run.sh --civ KOŞUL`.
- `scripts/v04_e_validation.py` (V0.3 Deney E'nin ortalama hız eşleştirmeli
  doğrulaması), `v04_performance.py`, `v04_run_main.sh`, `v04_analysis.py`.
- Belgeler: `V0.4_TEKNIK_KARAR.md` (bölüm bölüm ön kayıt), `MATEMATIK_V04.md`,
  `V0.4_GOREVLER.md`, `V0.4_RAPOR.md`; `exercises/v04/` (16 test);
  LEARNING_JOURNAL'a V0.3 ve V0.4 bölümleri.
- V0.3 altın veri regresyonu (`tests/data/v03_golden.npz`, `v0.3` tag'inden).

### Değişti
- `EvoWorld`'e uzatma kancaları (`_make_food`, `_make_brain`,
  `_founder_genomes`, `_place_offspring`, `LIFE_KEYS`). V0.3 davranışı bit
  düzeyinde aynı (altın veri testi).
- `EnergyLedger`: sinyal, paylaşım çıkışı/girişi/kaybı, tehlike, yaşlılık
  terimleri (varsayılan 0).
- `FoodField.rate_scale` (döngüler için; 1,0 iken değer aynı).
- Brain Inspector sosyal ağların 9 girdi ve 6 çıkışını etiketliyor.
- `genome.KIND_NAMES` += signaler, cheater.

- Deney E için temiz soy ölçütü (`final_frac_new`, bedavacı türü sayımıyla
  çapraz doğrulamalı; sonradan).

### Düzeltildi
- `reciprocity_weighted` kendine kenarları paydaya katıyordu (paylaşımda kendine
  aktarım olmadığından sonuçları etkilemez; görev testi yakaladı).
- Civilization Inspector'da üst üste binen tıklama alanlarında yanlış birey
  seçiliyordu.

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
