# AETHER — Yapay Yaşam Laboratuvarı

Kişisel araştırma ve öğrenme projesi: yapay zekâ, matematik, evrimsel
algoritmalar ve robotik.

**V0.1 — Origin of Life:** 30 otonom canlı, sürekli 2B dünya, enerji ve besin
ekonomisi, algılama, çarpışma, ölüm. Sinir ağı ya da öğrenme yok; amaç sağlam,
deterministik ve test edilmiş bir simülasyon altyapısı kurmak.

## Hızlı başlangıç

```bash
cd ~/aether_lab
./run.sh                 # görsel simülasyon (ilk çalıştırmada .venv kurulur)
./run.sh --seed 7        # farklı deney
./test.sh                # birim testleri
```

Ekransız (headless) deney yapıp sonucu CSV'ye yazmak için:

```bash
./run.sh --headless --steps 27000 --seed 3 --csv runs/seed3.csv   # 900 simülasyon saniyesi
```

Diğer seçenekler: `--creatures N`, `--food N`. Tüm parametreler
[aether/config.py](aether/config.py) içinde.

## Kontroller

| Tuş | İşlev |
|---|---|
| `SPACE` | duraklat / devam |
| `↑` / `↓` | hız: 0.25× … 64× |
| `→` | tek adım (duraklatılmışken) |
| `R` | aynı seed ile yeniden başlat |
| `N` | yeni seed (seed + 1) |
| `V` | tüm görüş konilerini göster |
| sol tık | canlı seç: enerjisini, algısını ve kararını izle |
| `S` | `runs/` altına istatistik CSV + ekran görüntüsü + config.json kaydet |
| `H` | yardım |
| `Q` / `ESC` | çıkış |

Canlıların rengi enerjiyi gösterir: kırmızı (az) → sarı → turkuaz (dolu).

## Mimari

```
            ┌──────────────────────── World.step() ──────────────────────────┐
            │                                                                │
 durum ──► sense() ──► Perception ──► brain.decide() ──► (itki, dönüş)       │
   ▲        sensors.py                brain.py                │              │
   │                                                          ▼              │
   │   food.spawn() ◄── apply_deaths() ◄── metabolism ◄── consume_food() ◄── physics
   │     food.py          energy.py        energy.py       energy.py      integrate +
   │                                                                      collisions
   └────────────────────────────────────────────────────────────────────────────┘
                     │ (yalnızca okur)
                     ▼
        viz/renderer.py + viz/charts.py  ◄──  app.py (olaylar, hız, duraklatma)
```

| Dosya | Sorumluluk |
|---|---|
| `aether/config.py` | Tüm parametreler (değiştirilemez dataclass) |
| `aether/creatures.py` | Popülasyon durumu: NumPy dizileri (SoA) |
| `aether/physics.py` | Tek tekerlek kinematiği, yarı-örtük Euler, duvar ve canlı çarpışmaları |
| `aether/sensors.py` | Görüş konisi, en yakın besin ve komşu |
| `aether/brain.py` | Kural tabanlı beyin: P-kontrol + OU gezinme + kaçınma |
| `aether/food.py` | Doyumlu Poisson besin doğumu |
| `aether/energy.py` | Metabolizma, beslenme, ölüm |
| `aether/stats.py` | Zaman serileri, Kaplan–Meier hayatta kalma eğrisi |
| `aether/world.py` | Adım sırası, seed yönetimi |
| `aether/app.py`, `aether/viz/` | Pygame arayüzü (çekirdek buna bağımlı değil) |
| `tests/` | 66 birim testi |

### Tasarım ilkeleri

- **Algı ve karar ayrık.** `Brain.decide(perception, population) -> (thrust, turn)`
  sözleşmesini uygulayan her sınıf beyin olarak kullanılabilir. V0.2'de
  `RuleBrain` yerine bir sinir ağı koymak için yalnızca bu sınıfı değiştirmek
  yeterli.
- **Diziler, nesneler değil (SoA).** Konumlar `(N, 2)` boyutlu bir matris.
  Kod matematiksel gösterime yakın kalıyor ve ileride PyTorch ile GPU'ya
  geçiş doğrudan yapılabiliyor.
- **Determinizm.** Sabit Δt, alt sistem başına ayrı rastgele sayı akışı
  (`SeedSequence.spawn`). Hız değiştirmek simülasyonun geçmişini değiştirmez.
- **Fizik bedende.** Motor sınırları (itki, dönüş) beyinde değil fizik
  katmanında uygulanıyor. Beyin ne isterse istesin fiziği bozamaz.

## Matematik

Her algoritmanın türetmesi: **[docs/MATEMATIK.md](docs/MATEMATIK.md)**

Euler entegrasyonu ve kararlılık · holonomik olmayan kısıt · atan2 ve dış
çarpım · P-kontrol · Ornstein–Uhlenbeck süreci ve durağan varyans türetmesi ·
konum tabanlı çarpışma (Jacobi) · v² enerji maliyeti ve ekonomik hız ·
Poisson süreci ve ortalama alan denklemi · PRNG ve ortak rastgele sayılar ·
Kaplan–Meier tahmincisi.

Testlerin bir kısmı, bu türetmeleri deneysel olarak doğruluyor (ör. OU
varyansı, Poisson'da ortalama = varyans, açlık süresi sınırları).

## Ortam

- Python 3.12 (sistem). `.venv`, `--system-site-packages` ile oluşturuldu:
  NumPy, pytest ve ileride kullanılacak PyTorch sistemden geliyor; yalnızca
  `pygame` venv'e kuruldu. Sisteme veya diğer projelere dokunulmadı.
- Ortamı sıfırlamak için: `rm -rf .venv && ./run.sh`

## Yol haritası (öneri)

| Sürüm | Konu | Öğrenme hedefi |
|---|---|---|
| **V0.1** | Altyapı ✓ | Sayısal entegrasyon, stokastik süreçler, test |
| V0.2 | Sinir ağı beyni (MLP, rastgele ağırlıklar) | İleri yayılım, aktivasyonlar, PyTorch |
| V0.3 | Üreme + mutasyon (neuroevolution) | Genetik algoritmalar, seçilim baskısı |
| V0.4 | Uzamsal ızgara, binlerce canlı, GPU | Algoritma karmaşıklığı, vektörleştirme |
| V0.5 | Pekiştirmeli öğrenme | Politika gradyanı, ödül tasarımı |
