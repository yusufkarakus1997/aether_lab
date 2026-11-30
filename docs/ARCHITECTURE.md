# AETHER — Mimari

Bu belge mevcut mimariyi (V0.2), korunması gereken değişmezleri ve gelecek
sürümlerin mimariye getireceği gereksinimleri anlatır. Son bölüm bir
**analizdir**: gelecek özellikler şimdiden uygulanmadı.

## 1. Katmanlar

```
┌──────────────────────────────────────────────────────────────────────────┐
│ arayüz        aether/app.py · aether/viz/ (renderer, inspector, charts)  │  yalnızca OKUR
├──────────────────────────────────────────────────────────────────────────┤
│ deney         aether/experiments/ (metrics, stats, batch, plots, probe)  │  World'leri koşturur, ölçer
│ öğrenme       aether/learning/ (es, train, fitness, seeds)               │  es.py simülasyonu bilmez
├──────────────────────────────────────────────────────────────────────────┤
│ beyin         aether/brain/ (base, instinct, logic, neural)              │  Algı → Eylem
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

## 5. Rastgelelik akışları

```
SeedSequence(seed)
 ├─ spawn[0]  başlangıç (canlı konumu, yönü, enerjisi)
 ├─ spawn[1]  besin (başlangıç + doğumlar)
 └─ spawn[2]  beyin (OU gürültüsü; NeuralBrain rastgele başlatma)
```

**Genişleme kuralı:** yeni bir akış (ör. V0.3 üreme/mutasyon) **sona**
eklenmeli: `spawn(4)`. `spawn(n)`'in ilk k çocuğu `spawn(k)` ile aynıdır (doğrulandı),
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

### V0.3 — Genesis

| Gereksinim | Bugünkü durum | O sürümde gereken değişiklik |
|---|---|---|
| Değişken popülasyon (doğum) | Sabit N dizi + `alive` maskesi | Kapasiteli diziler + boş slot yeniden kullanımı; tüm (N,·) diziler (defter, beyin durumu, iz) birlikte büyümeli |
| Kalıcı kimlik ve soy ağacı | Kimlik = dizi indeksi | Slot ≠ kimlik: `id`, `parent_id`, `generation` dizileri |
| Bireye özgü genom | NeuralBrain tüm popülasyon için tek θ (klon) | (N, P) parametre; toplu ileri yayılım `einsum('nij,nj->ni')` |
| Mutasyon/üreme rastgeleliği | 3 akış | 4. akış `spawn(4)` (§5): eski sonuçlar korunur |
| Üreme enerjisinin muhasebesi | Defter 6 terimli | Yeni terim: ebeveynden yavruya **aktarım** (yaratım değil) |
| Doğum zamanları farklı | `birth_time` dizisi ve KM sansürleme zaten var | — (hazır) |
| Farklı çevreler | Tek `SimConfig` | Çevre ön ayarları (config varyantları) |

### V0.4 — Civilization

| Gereksinim | Bugünkü durum | Gereken |
|---|---|---|
| İletişim kanalı | `Perception` sabit alanlı; `Action` 3 alanlı | `Action.signal (N,k)`, algıya "duyulan sinyal" alanları (varsayılan sıfır: geriye uyumlu) |
| Hafıza | Beyinler bireye özgü durum tutabiliyor (OU `wander`) | Rekürrent durum (ör. sızdıran integratör, GRU); doğum ve ölümde slotla taşınmalı |
| İletişim ve paylaşım maliyeti | Defter | Yeni terimler: iletişim maliyeti, ajanlar arası enerji aktarımı |
| Ölçek (yüzlerce+ ajan) | Algı ve çarpışma O(N²) | Uzamsal ızgara (spatial hashing) |
| Çoklu ajan RL | Öğrenme katmanı ES | PPO + parametre paylaşımı (PyTorch zaten `~/.local`'da) |

### V0.5 — Morphogenesis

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

1. Sabit popülasyon (V0.3'te çözülmeli).
2. Global fiziksel parametreler (V0.5).
3. O(N²) algı ve çarpışma (V0.4'te ölçek gerektiğinde).
4. Klon NeuralBrain (V0.3).
5. Arayüz tek bir dünyayı ve tek beyin türünü gösteriyor; karşılaştırma için
   bölünmüş ekran yok.
6. `results/` sürüm başına klasörleniyor. Uzun vadede deney kayıt defteri
   (manifest) faydalı olabilir.
