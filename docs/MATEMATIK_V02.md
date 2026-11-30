# AETHER V0.2 — Matematiksel Temeller

V0.1 belgesinin ([MATEMATIK.md](MATEMATIK.md)) devamı. Her bölümün başında
ilgili kod yazıyor.

1. [Enerji muhasebesi ve korunum](#1-enerji-muhasebesi-ve-korunum)
2. [İsrafsız eşik ve LogicBrain](#2-i̇srafsız-eşik-ve-logicbrain)
3. [Çok katmanlı algılayıcı (MLP)](#3-çok-katmanlı-algılayıcı-mlp)
4. [Girdi temsili, maskeler ve normalizasyon](#4-girdi-temsili-maskeler-ve-normalizasyon)
5. [Evrim stratejisi (OpenAI-ES)](#5-evrim-stratejisi-openai-es)
6. [Fitness: RMST ve grup seçilimi](#6-fitness-rmst-ve-grup-seçilimi)
7. [Ölçümler ve istatistik](#7-ölçümler-ve-istatistik)
8. [Deterministik paralellik](#8-deterministik-paralellik)
9. [Varsayımlar ve sınırlar](#9-varsayımlar-ve-sınırlar)
10. [Parametrelerin davranışa etkisi](#10-parametrelerin-davranışa-etkisi)
11. [Alternatif yöntemler](#11-alternatif-yöntemler-ve-neden-seçilmedikleri)

---

## 1. Enerji muhasebesi ve korunum

*Kod: `aether/ledger.py`, `energy.py`*

Her canlının enerjisindeki her değişiklik bir "hesaba" yazılır:

```
Σ E_son = Σ E_başlangıç + U − B − M + D

G  brüt alım       = yenen besin sayısı · 25
W  israf           = Σ max(0, E_önce + k·25 − 100)        (tavanda kırpılan)
U  faydalı kazanç  = G − W
B  bazal gider     = Σ c₀·Δt                                (yaşayan canlı-adımlar)
M  hareket gideri  = Σ c₁·v²·Δt
D  eksi bakiye     = Σ (−E) ölüm anında                     (E ≤ 0 iken 0'a çekilir)
```

D terimi neden var? Son adımda canlı örneğin 0,03 enerjiyle girer ve 0,05
harcar. Enerji −0,02 olur, ölüm kontrolü bunu 0'a çeker. Kayıtta 0,05 gider
yazıldı ama gerçekte yalnızca 0,03 vardı. Aradaki 0,02, D'dir.

**Doğrulama:** 20 seed × 27 000 adımda kapanış hatası en fazla 2,8·10⁻¹⁰.
Toplam akış ~5·10⁴ enerji olduğuna göre bağıl hata ~10⁻¹⁴, yani tamamen
kayan nokta yuvarlaması. Besin hesabı ise tam sayı ve hatasız:
`başlangıç + doğan − yenen = mevcut`.

**V0.1 israfının yeniden ölçümü (20 yeni seed, 200–219):**

| Pencere | Ortalama | ss | %95 GA |
|---|---|---|---|
| 600–900 s (V0.1 raporundaki pencere) | %47,5 | 3,3 | ±1,6 |
| 0–900 s (tüm bölüm) | %40,8 | 2,9 | ±1,3 |

V0.1'deki %47 dolaylı bir hesaptı (brüt − harcanan). Doğrudan ölçüm aynı
sonucu veriyor. İlk dakikalarda besin bol ve canlıların enerjisi henüz
tavanda olmadığı için tüm bölüm üzerindeki oran daha düşük çıkıyor.

## 2. İsrafsız eşik ve LogicBrain

*Kod: `aether/brain/logic.py`*

Kural: `E < θ·E_max` ise ye. Tek bir besin `e = 25` enerji verir. Yemeden
önce `E < θ·E_max` olduğundan, yedikten sonra:

```
E + e < θ·E_max + e
```

Tavanın aşılmaması (E + e ≤ E_max) için yeterli koşul:

```
θ·E_max + e ≤ E_max   ⇔   θ ≤ θ* = 1 − e/E_max = 0,75
```

**Sonuç 1:** θ ≤ 0,75 ise tek besinden israf matematiksel olarak sıfırdır.
İsraf ancak aynı adımda iki besin yenirse doğabilir (ör. E = 60, iki besin
→ 110 → 10 israf). `test_logic_at_waste_free_threshold_wastes_almost_nothing`
bu durumun gerçekte %1'in altında kaldığını doğruluyor.

**Sonuç 2 (ödünleşim):** θ küçüldükçe israf yine sıfırdır, ama canlı daha
düşük ortalama enerjiyle yaşar ve "tampon" küçülür. Besin uzun süre
bulunamazsa açlıktan ölme riski artar. θ* = 0,75, israfı sıfırlayan en büyük
(yani en güvenli) eşik. Bu iddiayı eşik taramasıyla deneysel olarak sınıyoruz
([V0.2_RAPOR.md](V0.2_RAPOR.md) §4).

**Uygulama ayrıntısı:** tok bir canlı için `food_seen` maskelenir, yani besin
algıdan silinir. Canlı besine doğru gitmez, OU gezinmesi yapar. Yalnızca "yeme"
deyip yine de besine koşsaydı, besinin üzerinde boşuna enerji harcardı.

**Tutarlılık testi:** θ > 1 ise herkes her zaman açtır. LogicBrain bu durumda
InstinctBrain'e bit düzeyinde eşit olmalı, çünkü aynı rastgele sayıları
aynı sırayla tüketiyor. `test_logic_with_threshold_above_one_equals_instinct`
bunu doğruluyor.

## 3. Çok katmanlı algılayıcı (MLP)

*Kod: `aether/brain/neural.py`*

### 3.1 İleri yayılım

```
z = W₁x + b₁          W₁ ∈ ℝ^{8×6}, b₁ ∈ ℝ⁸
h = tanh(z)           gizli katman
y = W₂h + b₂          W₂ ∈ ℝ^{3×8}, b₂ ∈ ℝ³     (doğrusal çıkış)
```

30 canlı aynı anda işlenir: X ∈ ℝ^{30×6} için `H = tanh(X W₁ᵀ + b₁)`.
Satırlar canlılar, sütunlar özellikler. Yayınlama (broadcasting) b₁'i her
satıra ekler.

**Parametre sayısı:** her katman (giriş + 1 bias) × çıkış kadar parametre içerir:

```
(6 + 1)·8 + (8 + 1)·3 = 56 + 27 = 83
```

Tüm parametreler tek bir θ ∈ ℝ⁸³ vektöründe tutulur. ES θ'yu düz bir vektör
olarak görür; `unpack` onu matrislere geri böler.

### 3.2 Neden tanh?

- **Sıfır merkezli:** tanh(0) = 0 ve çıktı (−1, 1) aralığında. Sigmoid ise
  (0, 1) aralığında ve ortalaması 0,5. Sıfır merkezli aktivasyonlar bir
  sonraki katmanın bias'ını daha az zorlar.
- **Doygunluk:** `tanh'(z) = 1 − tanh²(z)`. |z| ≫ 1 iken türev ≈ 0 olur ve
  nöron bir işaret dedektörüne dönüşür. Gradyanla öğrenmede bu "ölü gradyan"
  sorunudur. ES gradyan kullanmaz, ama doygun bir nöronun çıktısı ağırlık
  değişimlerine duyarsız kaldığı için arama yine yavaşlar (§4.4).

### 3.3 Çıkış dönüşümleri

| Çıkış | Dönüşüm | Aralık | Neden |
|---|---|---|---|
| itki | `a_max · σ(y₀)` | (0, 120) | Geri vites yok (v ≥ 0). σ(0) = 0,5, yani başlangıçta yarım itki. |
| dönüş | `ω_max · tanh(y₁)` | (−4, 4) rad/s | Simetrik; tanh(0) = 0, yani başlangıçta düz gider. |
| ye | `y₂ > 0` | {0, 1} | Deterministik eşik. ES türev istemediği için basamak fonksiyonu kullanılabilir. |

σ şu biçimde hesaplanır: `σ(z) = ½(1 + tanh(z/2))`. Matematiksel olarak
`1/(1 + e^{−z})` ile aynı, ama büyük negatif z'de `e^{−z}` taşmaz.

### 3.4 LeCun başlatması

`z = Σⱼ wⱼxⱼ`. Ağırlıklar ortalaması sıfır, varyansı v olan bağımsız
değişkenler ve E[xⱼ²] = q ise:

```
Var(z) = Σⱼ Var(wⱼ xⱼ) = n · v · q
```

Var(z) ≈ 1 istiyoruz; böylece z tanh'ın doğrusal bölgesine (|z| ≲ 1) düşer.
Buradan `v = 1/(n·q)` çıkar. q ≈ 1 varsayımıyla `w ~ N(0, 1/n_giriş)`.
`test_lecun_init_variance` 2 000 örnekle Var(W₁) ≈ 1/6 olduğunu doğruluyor.

## 4. Girdi temsili, maskeler ve normalizasyon

*Kod: `encode_inputs`; testler: `tests/test_brains.py`*

### 4.1 "Hiçbir şey görülmedi" nasıl temsil edilir?

Varsayılan (proximity): `x = 1 − d/R`; görülmezse x = 0, açı da 0.

Üç alternatifi karşılaştıralım:

| Kodlama | Görülmeyen | Temsil gücü | Fark nerede? |
|---|---|---|---|
| proximity | 0 | — | "yokluk = sessizlik" |
| distance | 1 (nöbetçi) | **proximity ile aynı** | yalnızca optimizasyon |
| degrees | 0, açı ±60° | **proximity ile aynı** | yalnızca optimizasyon |
| masked | 0 + "görüldü" biti | **daha fazla** | yeni bilgi + 16 parametre |

### 4.2 Afin eşdeğerlik teoremi

distance kodlamasında her durumda `x_d = 1 − x_p` geçerli, görülmeyen durum
için de (1 = 1 − 0). Bunu matris olarak yazalım: `x_d = A·x_p + c`. Burada
A köşegen bir matris (mesafe sütunlarında −1, diğerlerinde +1), c ise
mesafe sütunlarında 1, diğerlerinde 0 olan bir vektör. Bu durumda:

```
W·x_p + b = W·A⁻¹(x_d − c) + b = (W A⁻¹)·x_d + (b − W A⁻¹ c)
```

Yani her proximity ağının **tam olarak aynı** çıktıyı veren bir distance
ağı var: `W' = W A⁻¹`, `b' = b − W A⁻¹ c`. Aynı şey degrees için de geçerli
(A, açı sütunlarında 60). `test_distance_and_degrees_are_affine_transforms_of_proximity`
bunu sayısal olarak 10⁻¹² hassasiyetle doğruluyor.

**Sonuç:** Bu kodlamalar arasındaki performans farkları temsilden
kaynaklanamaz; **arama geometrisinden** kaynaklanır:

1. **Başlangıç:** b = 0 ve W ~ N(0, 1/n). distance'ta görülmeyen girdi 1
   olduğu için, "hiçbir şey yokken" bile her gizli nörona `Σ w` kadar sabit
   bir katkı gelir.
2. **L2 sönümü:** `λ|θ|²` cezası proximity'de "yok olanı yok say" çözümüne
   (küçük ağırlıklar) yakındır. distance'ta aynı davranış, bias'ın sabit
   katkıyı telafi etmesini gerektirir; bunun için daha büyük ağırlıklar lazım.
3. **İzotropik gürültü:** ES tüm parametreleri aynı σ ile sarsar. degrees'te
   açı girdisi 60 kat büyük olduğu için, o girdiye bağlı ağırlıklardaki σ = 0,1
   sarsıntı z'yi 6 birim oynatır, tanh tamamen doyar. Arama bu yönlerde aşırı
   duyarlı, diğer yönlerde ise duyarsız kalır; bu kötü koşullu (ill-conditioned)
   bir arama demek. CMA-ES kovaryansı uyarladığı için bu soruna karşı
   değişmezdir; OpenAI-ES değildir.

> **Deneysel not (V0.2 ablasyonu):** 3. maddeye dayanan "degrees belirgin
> şekilde kötü öğrenir" öngörüsü 20 nesilde **desteklenmedi**; degrees ilk
> nesillerde en hızlılar arasındaydı. Kötü koşulluluk her zaman kötü değildir:
> bazı yönlerde aşırı duyarlılık, o yönlerdeki davranışın (besine dönme)
> erken keşfini hızlandırabilir. Ayrıntı: V0.2_RAPOR.md §3.7.

### 4.3 Maskeler ve algısal örtüşme

proximity'de "menzil kenarında (d = R), tam önde (α = 0)" bir besin ile
"besin yok" aynı girdiyi üretir. Buna **algısal örtüşme** denir.
distance'ta da durum aynı, çünkü afin eşdeğerler. Bu örtüşme zararsız, çünkü
**süreklidir**: d → R iken x → 0. Kenardaki bir besine verilen tepki, besin
yokken verilen tepkiye yakın olur ve bu makul bir davranıştır.

Açı girdisi uzaklıkla ölçeklenmediği için pratikte örtüşme daha da dar:
menzil kenarındaki ama yandaki bir besin (α ≠ 0) "yok"tan ayırt edilebilir.
Tek belirsiz nokta "tam önde ve tam kenarda".

masked kodlaması iki "görüldü" biti ekler. Bu bitler girdilerin afin bir
fonksiyonu olmadığı için ağa gerçekten yeni bilgi verir ve kenarda süreksiz
(sıçramalı) bir tepkiye izin verir. Bedeli 16 parametre (99 toplam), yani
daha geniş bir arama uzayı. Ablasyon bu ikisinin dengesini ölçüyor.

### 4.4 Açı normalizasyonu

`α/(φ/2)` ile açı [−1, 1] aralığına iner ve diğer girdilerle aynı ölçeğe
gelir. Görüş açısı φ = 120° < 180° olduğu için **açı sarma problemi yok**:
α hiçbir zaman ±π'ye yaklaşmaz.

360° görüşte ise durum farklı olurdu: α = +179° ile α = −179° neredeyse aynı
yönü gösterir ama sayısal olarak birbirinin zıttıdır. Bu durumda açıyı
`(sin α, cos α)` çifti olarak kodlamak gerekir. Bu çift birim çember üzerinde
süreklidir.

## 5. Evrim stratejisi (OpenAI-ES)

*Kod: `aether/learning/es.py` (simülasyondan bağımsız), `train.py`*

### 5.1 Amaç

`J(θ) = E_seed[F(θ, seed)]` fonksiyonunu maksimize etmek istiyoruz. F bir
simülasyon sonucu: türevi yok, gürültülü ve basamaklı (yeme kararı `y₂ > 0`
bir eşik).

### 5.2 Gauss yumuşatma

F'nin türevi yok, ama F'nin Gauss ile **ortalaması** alınmış hali pürüzsüzdür:

```
J_σ(θ) = E_{ε~N(0,I)}[ F(θ + σε) ] = ∫ F(x) · N(x; θ, σ²I) dx
```

σ → 0 iken J_σ → J. σ > 0 iken J_σ, θ'ya göre türevlenebilir. Bunun için
F'nin türevlenebilir olması gerekmez, çünkü türev Gauss yoğunluğuna düşer.

### 5.3 Gradyanın türetilmesi (log-olabilirlik hilesi)

```
∇_θ J_σ = ∫ F(x) ∇_θ N(x; θ, σ²I) dx
        = ∫ F(x) N(x; θ, σ²I) ∇_θ log N(x; θ, σ²I) dx       (∇p = p ∇log p)
        = E_x[ F(x) ∇_θ log N(x; θ, σ²I) ]
```

`log N = −|x − θ|²/(2σ²) + sabit` olduğundan `∇_θ log N = (x − θ)/σ²`.
`x = θ + σε` koyarsak:

```
∇_θ J_σ(θ) = (1/σ) · E_ε[ F(θ + σε) · ε ]
```

Bu bir beklenen değer olduğu için Monte Carlo ile tahmin edilebilir: n tane
ε örneği çekilir, F değerlendirilir ve ortalama alınır.

**REINFORCE ile akrabalık:** Politika gradyanı `E[R · ∇ log π(a|s)]` aynı
hileyle türetilir. ES'te dağılım **parametreler** üzerinde, REINFORCE'ta
**eylemler** üzerinde. Bu yüzden ES "parametre uzayında policy gradient"
olarak da görülebilir.

### 5.4 Zıt çiftler (antithetic sampling)

Her ε için −ε de değerlendirilir:

```
ĝ = 1/(2nσ) Σᵢ [ F(θ + σεᵢ) − F(θ − σεᵢ) ] εᵢ
```

Neden daha iyi olduğunu Taylor açılımıyla görebiliriz:

```
F(θ ± σε) = F(θ) ± σ ∇F·ε + (σ²/2) εᵀHε ± O(σ³)
F(θ + σε) − F(θ − σε) = 2σ ∇F·ε + O(σ³)
```

F(θ) ve Hessian (H) terimleri **birbirini götürür**. Sonuçta
`ĝ ≈ (1/n) Σ (∇F·εᵢ) εᵢ` kalır ve beklenen değeri `E[εεᵀ]∇F = ∇F` olur.

F(θ) teriminin yok olması önemli: tek taraflı tahminde bu terim
`F(θ)·ε/σ` kadar bir gürültü ekler. F(θ) ≈ 0,8 ve σ = 0,1 iken bu,
gradyanın kendisinden çok daha büyük bir gürültü demek. Zıt çiftler bu
işlevi kusursuz bir "baseline" gibi görür ve bunu bedavaya yapar.

### 5.5 Sıra tabanlı skor şekillendirme

F değerleri yerine merkezlenmiş sıralar kullanılır:
`uᵢ = sıra(Fᵢ)/(P − 1) − 0,5 ∈ [−0,5; 0,5]`.

- **Monoton dönüşümlere değişmez:** F yerine F³ ya da e^F kullanılsa da
  güncelleme aynı kalır. `test_centered_ranks_properties` bunu doğruluyor.
- **Aykırı değere dayanıklı:** şanslı tek bir aday adımı domine edemez.
- **Ortalaması sıfır:** kendiliğinden bir baseline görevi görür.

Bedeli şu: artık tam olarak ∇J_σ değil, sıra-dönüştürülmüş bir hedefin
gradyanı tahmin ediliyor. Doğal evrim stratejileri (NES) teorisi bu hedefin
aynı optimumlara yöneldiğini gösterir.

### 5.6 Adam ve ağırlık sönümü

```
g ← ĝ − λθ                        (L2: F − (λ/2)|θ|² hedefinin gradyanı)
m ← β₁m + (1 − β₁)g               (birinci moment: momentum)
v ← β₂v + (1 − β₂)g²              (ikinci moment: parametre başına ölçek)
m̂ = m/(1 − β₁ᵗ),  v̂ = v/(1 − β₂ᵗ)  (sıfırdan başlamanın yanlılığını düzelt)
θ ← θ + η · m̂/(√v̂ + ε)            (yükseliş: maksimizasyon)
```

**Yanlılık düzeltmesi neden gerekli?** m₀ = 0 ve g durağan ise
`E[m_t] = (1 − β₁ᵗ)·E[g]` olur. t küçükken m sıfıra doğru yanlıdır;
`(1 − β₁ᵗ)` ile bölmek bu yanlılığı giderir. İlk adımda `m̂/√v̂ = g/|g|` olur,
yani adım boyu g'nin ölçeğinden bağımsız olarak η kadardır.
`test_adam_first_step_is_lr_sized` bunu doğruluyor.

### 5.7 Optimizer'ın simülasyondan bağımsızlığı

`OpenAIES` yalnızca şunu bilir: `ask() → adaylar`, `tell(skorlar)`.
`test_es_optimizes_sphere_without_simulation`, aynı sınıfın
`F(θ) = −|θ − θ*|²` küre fonksiyonunda (20 boyut) mesafeyi %90'dan fazla
kapattığını gösteriyor. Simülasyon yalnızca "skor üreten bir fonksiyon" olarak
dışarıdan bağlanıyor.

## 6. Fitness: RMST ve grup seçilimi

*Kod: `aether/learning/fitness.py`*

### 6.1 RMST = hayatta kalma eğrisinin altındaki alan

Bir canlının yaşam süresi T_i olsun. Negatif olmayan bir rastgele değişken
için `E[Y] = ∫₀^∞ P(Y > t) dt` (kuyruk formülü). Bunu `Y = min(Tᵢ, T)`
değişkenine uygularsak:

```
E[min(Tᵢ, T)] = ∫₀ᵀ P(Tᵢ > t) dt = ∫₀ᵀ S(t) dt        (RMST: kısıtlı ortalama hayatta kalma)
```

Fitness, bu değerin T'ye bölünmüş örneklem karşılığı:

```
F = (1/(N·T)) Σᵢ min(Tᵢ, T) = (1/T) ∫₀ᵀ Ŝ(t) dt
```

Ŝ burada Kaplan–Meier tahmini. `test_fitness_equals_area_under_kaplan_meier`
bu eşitliği basamak fonksiyonunun alanını hesaplayarak doğruluyor.

### 6.2 Hareketsizlik üst sınırı

Hareketsiz bir canlı için `dE/dt = −c₀` olur, dolayısıyla `Tᵢ = E₀,ᵢ/c₀ ≤ 80 s`.
Buradan `F_hareketsiz ≤ 80/300 = 0,267`. Ölçülen değer 0,22 (E₀ ortalaması
65, yani 65/300). Instinct ise 0,86 alıyor. Hareketsizlik en iyi strateji
olmaktan çok uzak.

### 6.3 Grup seçilimi: neden klon popülasyon?

İki tok canlıdan oluşan basit bir oyun düşünelim: biri tok (E = 90), öteki
aç (E = 10). Tek bir besin var ve önce tok olan temas ediyor.

| Tok canlının kararı | Tok canlının kazancı | Aç canlının kazancı | Grup |
|---|---|---|---|
| Yer | +10 (15 israf) | 0, ölebilir | +10 |
| Yemez | 0 | +25 | +25 |

Bireysel fitness'ta "yemez" seçeneğinin tok canlıya hiçbir faydası yok.
Hatta "yer" seçeneği, rakibi aç bırakarak dolaylı bir avantaj bile sağlıyor.
Grup fitness'ında ise "yemez" açıkça daha iyi.

Hamilton kuralı `r·B > C` bunu genelleştirir: akrabalık katsayısı r = 1
(klonlar) olduğunda, başkasına sağlanan fayda bireyin maliyetini geçtiği
anda fedakârlık seçilir.

## 7. Ölçümler ve istatistik

*Kod: `aether/experiments/metrics.py`, `stats.py`*

### 7.1 Tanımlar

| Ölçüm | Formül |
|---|---|
| Enerji israfı % | `100 · W/G` (tüm bölüm); "son 1/3" sürümü yalnızca bölümün son üçte birinde |
| Ortalama hayatta kalma | RMST = `(1/N) Σ min(Tᵢ, T)` (sansürlü ortalama, §6.1) |
| Faydalı enerji kazancı | `U = G − W` |
| Hareket maliyeti | `M = Σ c₁v²Δt` |
| Ölüm oranı | ölen / N₀ |
| Yeme anındaki enerji | yeme olaylarının öncesindeki E'nin ortalaması ve dağılımı |

### 7.2 Güven aralığı

n bağımsız seed için ortalama x̄, standart sapma s ve standart hata `SE = s/√n`.

```
%95 GA = x̄ ± t_{0,975; n−1} · SE
```

**Neden 1,96 değil t?** Gerçek σ bilinmiyor ve s ile tahmin ediliyor. Bu ek
belirsizlik `(x̄ − μ)/(s/√n)` oranını normal dağılım değil Student-t dağılımı
yapar. n = 30 için t = 2,045; n → ∞ iken 1,96'ya yaklaşır.

**s neden n − 1'e bölünüyor? (Bessel düzeltmesi)** x̄ verinin kendisinden
hesaplandığı için sapmalar `Σ(xᵢ − x̄) = 0` kısıtına uyar. Bu bir serbestlik
derecesi kaybettirir. n'e bölmek varyansı sistematik olarak küçük tahmin
ederdi; `E[Σ(xᵢ − x̄)²] = (n − 1)σ²`.

### 7.3 Eşleştirilmiş karşılaştırma ve ortak rastgele sayılar

Tüm beyinler **aynı seed'lerde** çalışıyor: başlangıçtaki canlı konumları,
enerjiler ve besinler birebir aynı (`test_equivalent_initial_conditions_across_brains`).
Bu yüzden her seed için fark `dᵢ = Xᵢ(A) − Xᵢ(B)` alınır ve GA bu farklardan
hesaplanır:

```
Var(X − Y) = Var X + Var Y − 2·Cov(X, Y)
```

Aynı ortamda ölçülen iki değer pozitif ilişkilidir (Cov > 0). "Zor" bir seed
iki beyin için de zordur, bu yüzden fark çok daha az gürültüyle ölçülür.
`test_paired_beats_independent_when_correlated` gürültüsü ortamdan gelen
yapay bir veride eşleştirilmiş GA'nın 5 kattan fazla dar olduğunu gösteriyor.

GA sıfırı içermiyorsa fark %95 düzeyinde anlamlıdır. Bu, eşleştirilmiş
t-testinin p < 0,05 sonucuyla aynı şeydir.

## 8. Deterministik paralellik

*Kod: `train.Evaluator`*

Paralel eğitim, `workers=1` ile `workers=14` arasında bit düzeyinde aynı
θ'yu üretiyor (`test_training_is_deterministic_and_parallel_safe`). Bunun üç
koşulu var:

1. Her görev `(θ, seed)` kendi içinde deterministik ve başka görevlerle
   durum paylaşmıyor.
2. `Pool.map` sonuçları görev **sırasıyla** döndürüyor, bitiş sırasıyla değil.
3. Rastgelelik (ES gürültüsü, seed seçimi) yalnızca ana süreçte,
   `SeedSequence(run_seed).spawn(3)` ile üretilen akışlardan geliyor.

`spawn` başlatma yöntemi seçildi, çünkü `fork` NumPy/BLAS iş parçacıklarıyla
kilitlenme riski taşıyor. İşçilerde `OMP_NUM_THREADS=1` ayarlı, böylece 8
süreç × N iş parçacığı yarışı da önleniyor.

---

## 9. Varsayımlar ve sınırlar

### 9.1 Model varsayımları

| Varsayım | Sonucu | Ne zaman bozulur? |
|---|---|---|
| Klon popülasyon (r = 1) ve grup fitness'ı | Fedakârlık (tokken yememek) seçilebilir (§6.3) | Bireysel genomlar (V0.3): ortak mallar ikilemi geri gelebilir |
| Deterministik, belleksiz politika `a = f(o)` | Davranış yalnızca **anlık** algıya bağlı | Algı kısmi olduğu için problem aslında bir POMDP. Belleksiz politika POMDP'de optimal olmayabilir (V0.4: hafıza) |
| Tek ortam (V0.1 parametreleri) | Sonuçlar bu ekolojiye özgü | Besin yoğunluğu, kıtlık, harita boyutu değişince |
| Basit kinematik, kayma ve atalet yok | Hız ve dönüş anında uygulanır (yalnızca sürtünme gecikmesi var) | Gerçek robot (V0.6): motor dinamiği, gecikme |

### 9.2 Yöntem varsayımları (OpenAI-ES)

- **Pürüzsüzleştirilmiş hedef:** ES `J` yerine `J_σ`'yı optimize eder. σ
  büyükse dar ama yüksek tepeleri "göremez", σ küçükse gradyan gürültüye boğulur.
- **İzotropik gürültü:** her yönde aynı σ. Girdi ölçeklerine duyarlı (§4.2).
  CMA-ES bu varsayımı kovaryansı öğrenerek kaldırır.
- **Yerel arama:** ES bir yerel optimuma yakınsar. V0.2'de 3 çalıştırma 2 farklı
  strateji buldu (çok modluluk).
- **Sıra dönüşümü hedefi değiştirir:** tam olarak ∇J_σ değil, sıraya
  dönüştürülmüş bir hedefin gradyanı tahmin edilir (§5.5).

### 9.3 İstatistik varsayımları

- **Analiz birimi seed'dir, canlı değil.** Aynı seed'deki 30 canlı birbirini
  etkiler (aynı besin havuzu), bağımsız değildir. 30 canlıyı 30 ayrı gözlem
  saymak **sahte tekrar** (pseudoreplication) olurdu ve GA'yı yapay olarak
  daraltırdı. Bu yüzden her seed bir gözlem.
- **t-GA:** farkların yaklaşık normal dağılmasını ya da n'nin merkezi limit
  teoremi için yeterince büyük olmasını varsayar. n = 30 ve hafif çarpık veride
  genellikle yeterli. Çok çarpık veride bootstrap ya da Wilcoxon kullanılabilir.
- **Kaplan–Meier:** sansürün bilgi taşımadığını varsayar. V0.2'de sansür yalnızca
  bölüm sonunda (idari sansür), yani varsayım sağlanıyor.

### 9.4 Yoklamanın sınırı

Ağ yoklaması (in silico), ağı **dağılım dışı** girdilerle de değerlendirebilir:
"besine temas halinde, hızlı, E = 0" gibi bir kombinasyon simülasyonda hiç
oluşmamış olabilir. Ağın oradaki çıktısı öğrenilmiş bir davranış değil, bir
ekstrapolasyondur. Bu yüzden yoklama her zaman davranışsal ölçümle (in vivo)
birlikte okunmalı.

## 10. Parametrelerin davranışa etkisi

| Parametre | Etki | Kaynak |
|---|---|---|
| `hunger_threshold` θ | θ ≤ 0,75 ⇒ israf ≈ 0. Hayatta kalma ters U, optimum θ ≈ 0,75–0,8 | **Ölçüldü** (20 seed, rapor §3.6) |
| Bölüm uzunluğu T | Uzun T ⇒ fitness tavandan iner ⇒ israf ↓ (%28 → %12, 20 nesil). Hareketsizlik sınırı E₀/(c₀T) küçülür | **Ölçüldü** (keşif, §3.8) |
| Çalıştırma seed'i | Farklı stratejiler (kısıtlamasız tarayıcı / kısıtlayıcı) | **Ölçüldü** (n = 3) |
| Girdi kodlaması | 20 nesilde ayırt edilebilir fark yok | **Ölçüldü, sonuçsuz** (n = 2) |
| `food_energy` e | θ* = 1 − e/E_max | Teori; B2 görevi sınar |
| `move_cost` c₁, `basal_cost` c₀ | Mesafe başına ekonomik hız √(c₀/c₁). Ağlar zaman başına maliyeti düşürmek için daha yavaşı seçti | Teori + davranış gözlemi |
| `food_spawn_rate` λ | Taşıma kapasitesi; kıtlıkta kısıtlamanın değeri artar (öngörü) | V0.1 kısmen; öngörü test edilmedi |
| ES σ | Küçük σ: yerel ama gürültülü gradyan. Büyük σ: daha düz J_σ, farklı optimum | Teori; test edilmedi |
| ES lr | Büyük ⇒ hızlı ama salınımlı; Adam'da ilk adım ≈ lr | Teori (+ Adam testi) |
| Popülasyon P | Gradyan varyansı ∝ 1/P; maliyet ∝ P | Teori |
| Gizli katman boyutu | Kapasite ↑, ama ES varyansı ∝ parametre sayısı d | Teori |
| Aday başına bölüm sayısı k | Fitness gürültüsü ∝ 1/√k; maliyet ∝ k | Teori |
| Ağırlık sönümü λ | θ küçük kalır, tanh doymaz; çok büyükse ağ hiçbir şey öğrenemez | Teori |

## 11. Alternatif yöntemler ve neden seçilmedikleri

| Konu | Seçilen | Alternatif | Neden şimdilik değil |
|---|---|---|---|
| Ağırlık optimizasyonu | OpenAI-ES | **CMA-ES** | Kovaryansı uyarlar, ölçeklemeye değişmez, d = 83 için uygun; ama uygulaması daha karmaşık. İyi bir V0.3 karşılaştırması |
| | | Genetik algoritma (+ çaprazlama) | V0.3'ün konusu (genom, çaprazlama) |
| | | NEAT (topoloji evrimi) | Mimari de evrimleşir; V0.3/V0.5 adayı |
| | | REINFORCE / PPO | Gecikmeli ve grup düzeyinde ödülde zor (V0.2_TEKNIK_KARAR §2); V0.4 çoklu ajan RL |
| | | Bayesci optimizasyon | Düşük boyut için (≲ 20); 83 parametrede verimsiz |
| Girdi kodlaması | proximity | distance, masked, degrees, sin/cos | Afin eşdeğer ya da ölçülebilir fark yok; 360° görüşte sin/cos gerekir |
| Fitness | RMST/T (grup) | yenen besin, −israf, ort. enerji, bireysel | Ödül hackleme ya da sosyal ikilem (TEKNIK_KARAR §4.1) |
| Güven aralığı | Student-t, eşleştirilmiş | Bootstrap, Wilcoxon işaretli sıra | t, n = 30'da yeterli ve kapalı formda; çarpık veri için alternatifler hazır |
