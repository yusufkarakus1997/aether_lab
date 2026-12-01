# AETHER — Mimari

Bu belge mevcut mimariyi (V0.3), korunması gereken değişmezleri ve gelecek
sürümlerin mimariye getireceği gereksinimleri anlatır. Son bölüm bir
**analizdir**: gelecek özellikler şimdiden uygulanmadı.

## 1. Katmanlar

```
┌──────────────────────────────────────────────────────────────────────────┐
│ arayüz        aether/app.py · aether/viz/ (renderer, inspector, charts)  │  yalnızca OKUR
├──────────────────────────────────────────────────────────────────────────┤
│ deney         aether/experiments/ (metrics, stats, batch, plots, probe,  │  World'leri koşturur, ölçer
│               evo_batch, evo_plots)                                      │
│ öğrenme       aether/learning/ (es, train, fitness, seeds)               │  es.py simülasyonu bilmez
├──────────────────────────────────────────────────────────────────────────┤
│ beyin         aether/brain/ (base, instinct, logic, neural, genome_brain)│  Algı → Eylem
├──────────────────────────────────────────────────────────────────────────┤
│ evrim (V0.3)  ecosystem (EvoWorld, Registry, EventLog) · genome ·        │  World'ün alt sınıfı
│               evolution_stats (RI, çeşitlilik, entropi, Price, Wilson)   │
├──────────────────────────────────────────────────────────────────────────┤
│ simülasyon    world · physics · sensors · energy · food · creatures      │  deterministik çekirdek
│               ledger (gözlem) · stats · config                           │
└──────────────────────────────────────────────────────────────────────────┘
```

Bağımlılıklar yalnızca **aşağı** doğrudur. Çekirdek pygame, matplotlib ya da
öğrenme koduna bağımlı değildir.

## 2. Bir simülasyon adımı

```
durum ──► sense() ──► Perception ──► brain.act() ──► Action(thrust, turn, eat)
                                                          │
  integrate_motion (yarı-örtük Euler, eyleyici doygunluğu) ◄┘
  → resolve_creature_collisions (Jacobi PBD) → resolve_walls
  → food_contact → consume_food (temas ∧ eat) → apply_metabolism
  → step_count += 1 → apply_deaths → food.spawn → stats.record
                    └──── EnergyLedger her akışı kaydeder ────┘
```

### 2.1 Ekosistem adımı (V0.3, `EvoWorld`)

`World.step` aynen çalışır. Sonundaki `_post_step(died)` kancasında sırasıyla:
ölenlerin slotları boşalır ve kayıt defterine ölüm yazılır → yok oluş kontrolü
(olay kaydı; **hiçbir canlı eklenmez**) → üreme (adaylar üreme akışından
rastgele permütasyonla, boş slot oldukça; ebeveyn enerjisi düşülür, genom
kopyalanıp mutasyona uğrar) → istatistik örnekleme.

**Slot ≠ kimlik:** popülasyon dizileri sabit kapasitelidir (slot), ama her
birey kalıcı ve benzersiz bir kimlik alır. Soy bilgisi kimlik üzerinden
`Registry`de tutulur. Arayüz seçimi de kimliğe bağlıdır, çünkü slotlar yeniden
kullanılır.

### 2.2 Medeniyet adımı (V0.4, `CivWorld`)

`CivWorld(EvoWorld)` adımı baştan yazar ama bütün V0.4 özellikleri kapalıyken
ve V0.3 genom düzeniyle **EvoWorld ile bit düzeyinde aynıdır**
(`tests/test_v03_regression.py`, `v0.3` tag'inden üretilmiş altın veri):

```
iletişim alımı (adım t−1−gecikme'nin sinyalleri; gürültü, kayıp, karıştırma)
→ sense() → act_social(algı, alınan sinyal, ses yönü) → (itki, dönüş, ye, sinyal×2, paylaş)
→ hareket → çarpışma → duvar → beslenme → paylaşım (artan slot sırası)
→ metabolizma + sinyal maliyeti + tehlikeli bölge → step_count += 1
→ açlık ölümleri → yaşlılık ölümleri (Gompertz) → çevre (hareketli yama / döngü)
→ besin doğumu → sinyal yayını → _post_step (slot boşalt, yok oluş, üreme, kayıt)
→ sosyal kayıt (1 s'de bir: temas, iletişim, sinyal–durum histogramı)
```

**Kontrollü koşu ≠ sandbox:** `CivConfig.mode = "controlled"` (toplu deneyler)
`intervene()`'i reddeder. Nedensel testler koşu sonunda dünyanın **kopyası**
üzerinde yapılır (`civ_batch.fork_metrics`). Arayüz her zaman
`mode = "sandbox"` kullanır: müdahaleler olay günlüğüne yazılır,
`replay_civ` ile yeniden oynatılır, kayıtlar `runs/sandbox/` altına gider.

## 3. Modüller

| Modül | Sorumluluk | Önemli tasarım kararı |
|---|---|---|
| `config.py` | Tüm parametreler (`frozen` dataclass) | Deney = değiştirilemez bir konfigürasyon nesnesi |
| `creatures.py` | `Population`: (N,·) NumPy dizileri | Structure of Arrays; ölüler silinmez, `alive` maskesi |
| `physics.py` | Kinematik, çarpışma, duvarlar | Motor sınırları beyinde değil fizikte (`np.clip`) |
| `sensors.py` | Görüş konisi, en yakın besin ve komşu | `atan2(u×d, u·d)`; argmin eşitlikte ilk indeks |
| `energy.py` | Metabolizma, beslenme, ölüm | Yeme yalnızca fiziksel temasla; `eat_mask` daraltır |
| `ledger.py` | Enerji muhasebesi | Yalnızca gözlem; simülasyon sayılarını değiştirmez |
| `food.py` | Doyumlu Poisson doğumu | Monomoleküler model (lojistik değil) |
| `world.py` | Adım sırası, seed akışları | `SeedSequence(seed).spawn(3)`: başlangıç / besin / beyin |
| `stats.py` | Zaman serileri, Kaplan–Meier | KM sansürlemeyi zaten destekliyor |
| `brain/` | `act(perception, pop) → Action` | Fabrika imzası `Brain(n, cfg, rng, **opts)` |
| `learning/` | OpenAI-ES, eğitim, seed ayrımı | Optimizer yalnızca `ask()/tell()` bilir |
| `experiments/` | Ölçüm, istatistik, toplu koşu | Eşleştirilmiş karşılaştırma (aynı seed'ler) |
| `viz/` | Pygame çizimi | Durumu okur; `pickle` baytlarıyla testli |
| `genome.py` (V0.3) | Genom düzeni, kopya semantiği, mutasyon, kurucular, fiziksel gen fenotipi, JSON | Değerler her zaman kopya (bellek paylaşımı yok) |
| `brain/genome_brain.py` (V0.3) | Slot başına tür, θ ve ağırlık; toplu ileri yayılım | Tek OU akışı: RNG tüketimi popülasyon bileşiminden bağımsız |
| `ecosystem.py` (V0.3) | EvoWorld, Registry, EventLog, müdahale, checkpoint, yeniden oynatma | Üreme enerji yaratmaz (defterde `repro_cost`) |
| `evolution_stats.py` (V0.3) | RI, ER, RMS çeşitlilik, Shannon, Gini, Wilson, Price, Spearman | Saf fonksiyonlar; çekirdek deney katmanına bağımlı değil |
| `viz/evolution.py` (V0.3) | Evrim paneli ve Evolution Inspector, soy renkleri, ısı haritası | Tıklanabilir öğeler `hitboxes`; çizim salt-okur |
| `spatial.py` (V0.4) | KD-ağacı aday çiftleri; seyrek algı, çarpışma, besin | `neighbor_search="kdtree"` ile bit düzeyinde aynı sonuç; varsayılan "brute" |
| `aging.py` (V0.4) | Gompertz tehlike, adım başına kesin ölüm olasılığı | Kapalıyken rastgele sayı çekmez |
| `comm.py` (V0.4) | Yerel 2 kanallı sinyal; gecikme, gürültü, kayıp, karıştırma, maliyet | Bütün alımlar tek anlık görüntüden; anlam kodlanmaz |
| `sharing.py` (V0.4) | Enerji aktarımı (en yakın komşu, η, kapasite) | Enerji yaratılamaz; kendine aktarım yok |
| `brain/social.py` (V0.4) | FF/RNN sosyal ağlar, s2 gömmesi, signaler kontrolü, bedavacı, SPI yoklaması | Gizli durum kalıtılmaz (doğumda 0) |
| `civilization.py` (V0.4) | CivWorld, senaryolar, CivRecorder, sandbox müdahaleleri, `replay_civ` | Özellikler kapalıyken = EvoWorld |
| `social_graph.py` (V0.4) | Zaman kutulu etkileşim grafikleri, karşılıklılık, Louvain, boş modeller, karşılıklı bilgi | Kimlikler kalıcı birey kimliği |
| `experiments/civ_batch.py` (V0.4) | Koşullar, ölçümler, fork kolları, Deney E istilası | Analiz birimi koşu |
| `viz/civilization.py` (V0.4) | Civilization Inspector: bağlantılar, paylaşım, hafıza, sosyal ağ, kontroller | Çizim salt-okur (`test_civ_ui.py`) |
| `morpho/` (V0.5) | Bağımsız robot tasarım modülü (MuJoCo 3.17). V0.1–V0.4 ekosistemine dokunmaz | Fizik MuJoCo'da; geri kalan her şey saf Python/NumPy |
| `morpho/catalog.py` | Varsayımsal bileşen kataloğu (motor, dişli, batarya, sensör, malzeme) | Motor torku ve hızı aynı (V, R, k)'dan türetilir; bağımsız gen yok |
| `morpho/genome.py` | 15 genli morfoloji genomu, kod çözme, mutasyon, çaprazlama, `Individual` (JSON), `Lineage` | Kütle/KM/atalet gen değil; konumlar şasiye göre kesir |
| `morpho/body.py` | Genom → bileşenler → kütle, KM, atalet (paralel eksen), statik analiz, 10 statik kısıt | MuJoCo'nun derlediği atalet ile 10⁻⁹ eşit (iki bağımsız yol) |
| `morpho/motor.py` | DC motor + dişli (afin aktüatör), enerji defteri, batarya akım sınırlayıcı, ısıl model | Defter özdeşliği; batarya enerji kazanamaz (geri kazanım yok) |
| `morpho/mjcf.py` | Robot + parkur → MJCF | Yuvarlanma direnci eklem sürtünmesi (condim 6 titreşim üretti) |
| `morpho/worlds.py` | A düz, B engebeli, C eğim, D koridor; parkur seed'leri; model bozulmaları | Eğitim ve değerlendirme seed aralıkları ayrık |
| `morpho/control.py` | Sinir ağı (14-12-2) ve klasik kontrolcü; ortak G/Ç anlamı | Işın ölçeği gövdeden bağımsız (exp(−d/2 m)) |
| `morpho/sim.py` | `Episode`: 50 Hz kontrol, 500 Hz fizik, ölçütler, bitiş koşulları, anomali | Stüdyo ve başsız koşu AYNI `step_control` |
| `morpho/validation.py` | Analitik referanslar (hız, ivme, eğim, devrilme, kayma, enerji, temas, Δt, kızaklı dönüş) | MuJoCo'dan bağımsız hesap; protokol ölçümden önce |
| `morpho/pareto.py` | Baskınlık, kısıtlı baskınlık, baskınlanmayan sıralama, kalabalık, kesin hiperhacim | Saf fonksiyonlar |
| `morpho/optim.py` | NSGA-II, OpenAI-ES sarmalayıcısı, rastgele arama; kollar; eşit bölüm bütçesi; checkpoint | Statik ihlalli aday simüle edilmez, bütçe harcamaz |
| `morpho/export.py` | Genom JSON, MJCF, URDF taslağı, STL, BOM, kontrolcü, rapor | URDF MuJoCo'da ve ROS 2 `check_urdf`'te geçerli |
| `experiments/morph_batch.py` (V0.5) | Koşu = bağımsız optimizasyon tekrarı; ev, aktarım, dayanıklılık değerlendirmesi | Analiz birimi koşu |
| `viz/studio.py` (V0.5) | Morphogenesis Studio: 3B görünüm, telemetri, genom, Pareto, soy, karşılaştırma, kayıt | Çizim fiziği değiştirmez (bit düzeyinde testli) |

## 4. Değişmezler (testlerle korunur)

| Değişmez | Test |
|---|---|
| InstinctBrain = V0.1, bit düzeyinde | `test_v01_regression.py` |
| Aynı seed + aynı beyin ⇒ aynı durum | `test_world.py`, `test_inspector.py::test_gui_run_equals_headless_run` |
| Hız ayarı yalnızca adım sayısını değiştirir | `test_speed_independence_chunked_runs` |
| Arayüz durumu değiştirmez | `test_rendering_does_not_mutate_world` |
| Enerji korunumu: `ΣE_son = ΣE_baş + U − B − M + D` | `test_ledger.py` |
| Besin hesabı: `başlangıç + doğan − yenen = mevcut` | `test_ledger.py` |
| Test seed'leri eğitimde kullanılmaz | `test_learning.py` |
| Paralel eğitim = seri eğitim | `test_training_is_deterministic_and_parallel_safe` |
| Kayıtlı V0.2 sonucu birebir yeniden üretilir | `test_v02_regression.py` |
| Ekosistem (üreme yok, hepsi Instinct) = V0.2 World | `test_no_reproduction_instinct_equals_v02_world_bitwise` |
| Üreme dahil enerji korunumu: `ΣE = ΣE_kurucu + U − B − M − C + D` | `test_energy_conservation_over_evolution` |
| Checkpoint'ten devam = kesintisiz koşu | `test_checkpoint_resume_is_bitwise_identical` |
| Müdahale günlüğü yeniden oynatılınca aynı sonuç | `test_interventions_are_logged_and_replayable` |
| Ekosistem arayüzü durumu değiştirmez | `test_rendering_never_mutates_ecosystem` |
| V0.3 davranışı (EvoWorld ve özellikleri kapalı CivWorld) `v0.3` koduyla aynı | `test_v03_regression.py` |
| KD-ağacı = tüm çiftler (algı, çarpışma, besin, uzun koşular) | `test_spatial.py` |
| Tam V0.4 korunumu: `ΣE = ΣE₀ + U − B − M − C − S − L − Z − A + D` | `test_full_world_conserves_energy_and_food` |
| Yaşlanma = analitik Gompertz (kohort, 4 ss) | `test_cohort_matches_analytic_survival` |
| Checkpoint'ten devam, gizli durum dahil | `test_checkpoint_resume_bitwise_including_hidden_state` |
| Sandbox müdahaleleri (arayüz tuşları dahil) yeniden oynatılınca aynı | `test_controlled_mode_rejects_interventions_and_sandbox_replays`, `test_view_keys_do_not_log_but_controls_do_and_replay` |
| Medeniyet arayüzü durumu değiştirmez | `test_rendering_never_mutates_world` (test_civ_ui) |
| Yaşlanma "v0.4" modu = V0.4 (varsayılan); "v0.5" adım sınırlarında S(a)'yı tam üretir | `test_aging.py`, `test_aging_v05.py` |
| V0.4 Deney E ölçütü: her yanlış tanım yakalanır; kayıtlı sonuçta çapraz doğrulama | `test_e_metric_v04.py` |
| Python bileşik kütle/KM/atalet = MuJoCo derlemesi | `test_morpho_body.py::test_mass_com_inertia_match_mujoco` |
| Enerji defteri özdeşliği; batarya enerji kazanmaz | `test_morpho_physics.py` |
| Aynı robot + kontrolcü + parkur ⇒ bit düzeyinde aynı bölüm | `test_episode_is_bitwise_deterministic` |
| Eşit bölüm bütçesi (aşılamaz) | `test_equal_budget_never_exceeded` |
| Checkpoint'ten devam = kesintisiz optimizasyon | `test_checkpoint_resume_identical` |
| Dışa aktarılan MJCF/URDF yeniden yüklenince aynı kütle | `test_export_and_reload` |
| Stüdyo çizimi fiziği değiştirmez | `test_morpho_studio.py::test_rendering_does_not_change_physics` |

## 5. Rastgelelik akışları

```
SeedSequence(seed)
 ├─ spawn[0]  başlangıç (canlı konumu, yönü, enerjisi)
 ├─ spawn[1]  besin (başlangıç + doğumlar)
 └─ spawn[2]  beyin (OU gürültüsü; NeuralBrain rastgele başlatma)
```

V0.3 ekosistemi `spawn(5)` kullanır: … + `spawn[3]` üreme (sıra, yerleşim) +
`spawn[4]` mutasyon (ve rastgele kurucu genomları).

V0.4 `CivWorld` `spawn(7)` kullanır: … + `spawn[5]` iletişim (gürültü, kayıp,
karıştırma) + `spawn[6]` yaşlanma. Fork kollarındaki hafıza karıştırma kendi
yerel üretecini kullanır (ana koşuya dokunmaz).

**Genişleme kuralı:** yeni bir akış **sona** eklenmeli. `spawn(n)`'in ilk k çocuğu `spawn(k)` ile aynıdır (doğrulandı),
bu yüzden eski deneyler bit düzeyinde aynı kalır. Var olan bir akışın tüketim
sırasını değiştirmek ise eski sonuçları geçersiz kılar.

## 6. Dosya düzeni ve veri

| Yer | İçerik | Git |
|---|---|---|
| `aether/` | Kaynak kod | ✓ |
| `tests/`, `tests/data/` | Testler, golden veri | ✓ |
| `exercises/v0x/` | Öğrenme görevleri (ana test paketine dahil değil) | ✓ |
| `models/` | Rapordaki modeller (.npz, birkaç KB) | ✓ |
| `results/v0.x/` | Raporun ham sonuçları ve grafikleri | ✓ |
| `scripts/` | Yeniden üretim betikleri | ✓ |
| `runs/` | Ara eğitim çıktıları, GUI kayıtları | ✗ (`.gitignore`) |

## 7. Gelecek sürümlerin mimari gereksinimleri (analiz; uygulanmadı)

Her satır şunu söylüyor: o sürüm geldiğinde mevcut yapının nerede zorlanacağı
ve bugünkü kararların buna nasıl hazırlık yaptığı.

### V0.3 — Genesis ✅ (uygulandı)

Aşağıdaki tablo V0.2 sonunda yazılmıştı. Hepsi V0.3'te uygulandı: kapasiteli
diziler + slot yeniden kullanımı, `Registry`'de kimlik ve soy, slot başına θ
(`GenomeBrain`), `spawn(5)`, defterde `repro_cost`, çevre ön ayarları
(`EvoCondition`, yama besin).

| Gereksinim | V0.2'deki durum | V0.3'teki çözüm |
|---|---|---|
| Değişken popülasyon (doğum) | Sabit N dizi + `alive` maskesi | Kapasiteli diziler + boş slot yeniden kullanımı; tüm (N,·) diziler (defter, beyin durumu, iz) birlikte büyümeli |
| Kalıcı kimlik ve soy ağacı | Kimlik = dizi indeksi | Slot ≠ kimlik: `id`, `parent_id`, `generation` dizileri |
| Bireye özgü genom | NeuralBrain tüm popülasyon için tek θ (klon) | (N, P) parametre; toplu ileri yayılım `einsum('nij,nj->ni')` |
| Mutasyon/üreme rastgeleliği | 3 akış | 4. akış `spawn(4)` (§5): eski sonuçlar korunur |
| Üreme enerjisinin muhasebesi | Defter 6 terimli | Yeni terim: ebeveynden yavruya **aktarım** (yaratım değil) |
| Doğum zamanları farklı | `birth_time` dizisi ve KM sansürleme zaten var | — (hazır) |
| Farklı çevreler | Tek `SimConfig` | Çevre ön ayarları (config varyantları) |

### V0.4 — Civilization ✅ (uygulandı)

Aşağıdaki tablo V0.3 sonunda yazılmıştı. Gerçekleşen: `Action` alt sınıfı
`SocialAction(signals, share)`; algıya alınan sinyal + ses yönü girdileri
(`encode_social`); Elman RNN (GRU yerine, ölçülmüş gereksinim yokken);
deftere S, L, Z, A terimleri; KD-ağacı komşuluk araması (ızgara yerine; aynı
sonuç, ölçümle seçildi). Çoklu ajan RL (PPO) **uygulanmadı**: öğrenme yalnızca
evrimle.

V0.3'ten gelen notlar:

- Üreme kararı şimdilik otomatik (eşik). V0.4'te bir "üre" çıkışı eklenirse
  `Action`'a yeni bir alan gerekir.
- İletişim sinyalleri slot başına diziler olmalı ve doğumda sıfırlanmalı
  (`GenomeBrain.set_slot` örüntüsü).
- Algı yalnızca yaşayanlar üzerinden O(A²) (V0.3 optimizasyonu). A ≈ 120'de
  adım başına ~1 ms. Yüzlerce ajan için uzamsal ızgara gerekecek.

| Gereksinim | Bugünkü durum | Gereken |
|---|---|---|
| İletişim kanalı | `Perception` sabit alanlı; `Action` 3 alanlı | `Action.signal (N,k)`, algıya "duyulan sinyal" alanları (varsayılan sıfır: geriye uyumlu) |
| Hafıza | Beyinler bireye özgü durum tutabiliyor (OU `wander`) | Rekürrent durum (ör. sızdıran integratör, GRU); doğum ve ölümde slotla taşınmalı |
| İletişim ve paylaşım maliyeti | Defter | Yeni terimler: iletişim maliyeti, ajanlar arası enerji aktarımı |
| Ölçek (yüzlerce+ ajan) | Algı ve çarpışma O(N²) | Uzamsal ızgara (spatial hashing) |
| Çoklu ajan RL | Öğrenme katmanı ES | PPO + parametre paylaşımı (PyTorch zaten `~/.local`'da) |

### V0.5 — Morphogenesis ✅ (uygulandı, ayrı modül olarak)

V0.4'te öngörülen yol (2B ekosisteme bireysel gövde) yerine görev tanımına uygun olarak
**bağımsız** bir robot tasarım modülü (`aether/morpho/`, MuJoCo) kuruldu; ekosistem
değişmedi. Fizik motoru kararı: MuJoCo 3.17 (V0.5_TEKNIK_KARAR §2). Pareto: kendi NSGA-II
(`pareto.py`, `optim.py`); `es.py` arayüzü değişmeden sarmalandı. Dışa aktarım: MJCF +
URDF taslağı (SDF yok). Aşağıdaki tablo V0.4'teki analizdir:

| Gereksinim | Bugünkü durum | Gereken |
|---|---|---|
| Bireye özgü gövde | `radius`, `max_speed`, `drag`, `vision_*` global (`SimConfig`) | Population'a (N,) diziler. NumPy yayınlaması skaler ↔ dizi geçişini kolaylaştırıyor |
| Gerçekçi fizik | Kendi kinematiğimiz | Fizik motoru değerlendirmesi (Box2D/pymunk/MuJoCo); karar kaydı ile |
| Çok amaçlı optimizasyon | Tek skaler fitness | Pareto (ör. NSGA-II); `es.py` arayüzü genişler |
| Tasarım dışa aktarımı | — | URDF/SDF üretimi |

### V0.6 — Embodiment

| Gereksinim | Bugünkü durum | Gereken |
|---|---|---|
| Politika sınırı | `Brain.act(Perception) → Action` | Aynı sınır gerçek robotta da politika arayüzü olur |
| Hareket komutu | (itki, dönüş) tek tekerlek modeli | Diferansiyel sürüşlü robotun `cmd_vel` (v, ω) eşlemesi doğrudan; itki → hız adaptörü |
| Sensör adaptörü | Algı simülasyondan geliyor | ROS 2 topic → `Perception`; gürültü ve gecikme katmanı |
| Inference | NumPy MLP, 83 parametre | Jetson / RPi5'te bağımlılıksız NumPy ya da ONNX |
| Güvenlik | Fizikte eyleyici doygunluğu | Politikadan **bağımsız** donanım güvenlik katmanı (watchdog, hız sınırı, acil durdurma) |
| Domain randomization | `SimConfig` sabit | Parametre aralıklarından örnekleme |

## 8. Bilinen mimari borçlar

1. ~~Sabit popülasyon~~ → V0.3'te kapasiteli dizilerle çözüldü.
2. Global fiziksel parametreler → V0.3'te isteğe bağlı bireysel diziler eklendi
   (`vision_range`, `accel_limit`, `speed_limit`, `basal_rate`). V0.5'te
   gövde genleri için genişletilecek.
3. ~~O(A²) algı ve çarpışma~~ → V0.4'te KD-ağacı (isteğe bağlı; N = 1 000'de 5–8 kat). Sosyal kayıttaki temas
   örneklemesi ve iletişim "brute" yolunda hâlâ O(A²).
7. Sosyal kayıt kenar sözlüklerini Python döngüleriyle güncelliyor; N ≈ 1 000'de arayüz ~10 kare/s.
4. ~~Klon NeuralBrain~~ → V0.3'te `GenomeBrain` ile bireysel ağırlıklar.
5. Arayüz tek bir dünyayı ve tek beyin türünü gösteriyor; karşılaştırma için
   bölünmüş ekran yok.
6. `results/` sürüm başına klasörleniyor. Uzun vadede deney kayıt defteri
   (manifest) faydalı olabilir.
