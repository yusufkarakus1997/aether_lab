# AETHER V0.3 — Matematiksel Temeller: Genesis

V0.1 ([MATEMATIK.md](MATEMATIK.md)) ve V0.2 ([MATEMATIK_V02.md](MATEMATIK_V02.md))
belgelerinin devamı. Her bölümün başında ilgili kod yazıyor.

1. [Bernoulli ve binom dağılımı](#1-bernoulli-ve-binom-dağılımı)
2. [Gauss dağılımı ve mutasyonun geometrisi](#2-gauss-dağılımı-ve-mutasyonun-geometrisi)
3. [Mutasyon ve seçilim: Price denklemi](#3-mutasyon-ve-seçilim-price-denklemi)
4. [Doğal ve yapay seçilim](#4-doğal-ve-yapay-seçilim)
5. [Popülasyon dinamiği](#5-popülasyon-dinamiği)
6. [Shannon entropisi ve etkin soy sayısı](#6-shannon-entropisi-ve-etkin-soy-sayısı)
7. [Genetik çeşitlilik](#7-genetik-çeşitlilik)
8. [Evrimsel oyun teorisine giriş](#8-evrimsel-oyun-teorisine-giriş)
9. [Genotip ve fenotip](#9-genotip-ve-fenotip)
10. [İstatistik: oranlar, etki büyüklüğü, analiz birimi](#10-istatistik-oranlar-etki-büyüklüğü-analiz-birimi)
11. [Varsayımlar ve sınırlar](#11-varsayımlar-ve-sınırlar)

---

## 1. Bernoulli ve binom dağılımı

*Kod: `genome.mutate` (maske)*

Bir gen ya mutasyona uğrar (1) ya da uğramaz (0). Olasılığı p olan bu iki
sonuçlu deneye **Bernoulli** denir:

```
P(X = 1) = p,    P(X = 0) = 1 − p
E[X] = p,        Var[X] = E[X²] − E[X]² = p − p² = p(1 − p)
```

G genin her biri **bağımsız** olarak mutasyona uğrarsa, mutasyona uğrayan gen
sayısı K = Σ Xᵢ **binom** dağılır:

```
P(K = k) = C(G, k) · p^k · (1 − p)^(G−k)
E[K] = G·p,      Var[K] = G·p·(1 − p)        (bağımsız değişkenlerin varyansları toplanır)
```

**Sayılarla** (G = 84, p = 0,1): E[K] = 8,4 gen, ss = √(84·0,1·0,9) ≈ 2,75.
Hiç mutasyon olmama olasılığı `(1 − p)^G = 0,9^84 ≈ 1,4·10⁻⁴`, yani neredeyse
her yavru en az bir gende farklıdır. Ekosistem kayıt defterindeki `n_mutated`
sayıları bu dağılımdan gelir; `test_mutation_distribution` 200 000 genle
binomun ortalamasını 4σ içinde doğruluyor.

**Neden her gen bağımsız?** Bu en basit model. Biyolojide mutasyonlar
kümelenebilir ve bazı bölgeler daha değişkendir. Bağımsızlık varsayımı
modelin bir sınırıdır (§11).

## 2. Gauss dağılımı ve mutasyonun geometrisi

*Kod: `genome.mutate` (gürültü)*

Mutasyona uğrayan gene `σ·ξ` eklenir, ξ ~ N(0, 1):

```
f(x) = 1/(σ√(2π)) · exp(−(x − μ)² / (2σ²))
```

Değerlerin %68'i μ ± σ, %95'i μ ± 1,96σ, %99,7'si μ ± 3σ içinde kalır.

**Bağımsız Gauss değişkenlerin toplamı da Gauss'tur ve varyansları toplanır.**
Bunu kullanarak bir yavrunun ebeveynden beklenen kare uzaklığını hesaplayalım
(Δᵢ = Xᵢ·σ·ξᵢ):

```
E[Δᵢ] = E[Xᵢ]·σ·E[ξᵢ] = 0
E[Δᵢ²] = E[Xᵢ]·σ²·E[ξᵢ²] = p·σ²             (Xᵢ² = Xᵢ, E[ξ²] = 1)
E[|Δ|²] = Σᵢ E[Δᵢ²] = G·p·σ²
```

Varsayılan değerlerle (G = 83 beyin geni, p = 0,1, σ = 0,05) bu bir nesilde
`E|Δ|² ≈ 0,021`, RMS ≈ 0,14 eder. Ağırlık vektörünün kendi normu
≈ 0,6·√83 ≈ 5,5 olduğundan bir mutasyon genomu yaklaşık %2,6 oynatır.

### 2.1 Nötr sürüklenme: rastgele yürüyüş

Seçilim yokken bir soy hattı boyunca mutasyonlar birikir. Her nesil bağımsız
bir Δ ekler, dolayısıyla:

```
g_t = g_0 + Δ₁ + Δ₂ + … + Δ_t
E[|g_t − g_0|²] = t · G·p·σ²          (varyanslar toplanır → doğrusal büyüme)
```

Bu bir **rastgele yürüyüştür**: uzaklık t ile değil, √t ile büyür. 30 nesilde
RMS uzaklık √(30·0,021) ≈ 0,79, yani normun ~%14'ü. **Seçilim** bu yürüyüşü
yönlendirir: uygun yönlere yapılan adımlar daha çok yavru bırakır.

## 3. Mutasyon ve seçilim: Price denklemi

*Kod: `evolution_stats.price_selection_differential`*

Bir özellik z'nin (örneğin kısıtlama indeksi RI) popülasyon ortalamasının bir
nesilde nasıl değiştiğini **Price denklemi** tam olarak ayrıştırır:

```
Δz̄ = Cov(w, z)/w̄  +  E[w·Δz]/w̄
       └ seçilim ┘   └ aktarım (mutasyon, sapma) ┘
```

w bireyin yavru sayısı (uyum), Δz ise yavrunun ebeveynden farkıdır.

- **Seçilim terimi** S = Cov(w, z)/w̄: daha çok yavru bırakanların z'si
  ortalamadan yüksekse ortalama yükselir. Mutasyon olmasa bile çalışır.
- **Aktarım terimi:** mutasyon yönlü değilse (E[Δ] = 0) ortalamada küçüktür.
  Ama varyansı artırarak seçilimin üzerinde çalışacağı ham maddeyi sağlar.

**Neden önemli?** H1'in mekanizmasını doğrudan ölçer. Bencil beslenme
seçiliyorsa, düşük RI'lı bireyler daha çok yavru bırakır, yani **S(RI) < 0**.
Her koşuda `price_ri` bu terimi hesaplıyor (V0.3 raporu).

**Türetme (seçilim kısmı).** Yavru neslindeki ortalama `z̄' = Σ wᵢ zᵢ' / Σ wᵢ`
(her ebeveyn wᵢ yavru bırakır, yavruların ortalama özelliği zᵢ' = zᵢ + Δzᵢ):

```
z̄' − z̄ = Σ wᵢ (zᵢ + Δzᵢ)/Σ wᵢ − z̄
       = [ (1/N)Σ wᵢ zᵢ − w̄ z̄ ] / w̄ + (1/N)Σ wᵢ Δzᵢ / w̄
       = Cov(w, z)/w̄ + E[wΔz]/w̄
```

## 4. Doğal ve yapay seçilim

| | Yapay seçilim (V0.2: ES, klasik GA) | Doğal seçilim (V0.3: ekosistem) |
|---|---|---|
| Uyum | Dışarıdan tanımlı fonksiyon (RMST/T) | Tanımlı değil: hayatta kalma ve üremenin **sonucu** |
| Seçen | Algoritma (sıralama, kesme) | Çevre (besin, rekabet) |
| Seçilim birimi | Seçilen birim (V0.2'de koloni) | Birey (ve dolaylı olarak akrabalar) |
| Frekansa bağımlılık | Yok (skor sabit) | Var: bir stratejinin değeri diğerlerinin sıklığına bağlı |
| Sonuç | Tasarımcının hedefi (ve onun açıkları) | Bireyin üreme başarısını artıran her şey, "bencil" özellikler dahil |

V0.2'deki kısıtlama **koloni düzeyindeki yapay seçilimle** ortaya çıktı.
V0.3'ün sorusu, aynı davranışın **bireysel doğal seçilim** altında kalıp
kalmayacağı.

**Yapay seçilime kayma riski:** "Dışarıdan en iyileri seç, diğerlerini sil"
yapılmıyor. Ama kapasite sınırı da gizli bir seçici gibi davranabilir: boş slot
yoksa kimse doğamaz, bu da bir "doğum piyangosu" demek. Kapasite deneyi bu
etkiyi ölçüyor.

## 5. Popülasyon dinamiği

*Kod: `ecosystem.EvoWorld._reproduce`, `evo_batch.evo_summary`*

### 5.1 Doğum-ölüm süreci

Kişi başına doğum oranı b ve ölüm oranı d ise beklenen dinamik:

```
dN/dt = (b − d)·N
```

b > d ise üstel büyüme, b < d ise sönme. Besin sınırlı olduğu için b,
popülasyon yoğunluğuyla düşer (kişi başına daha az besin). Bu, **lojistik**
benzeri bir denge yaratır:

```
dN/dt = r·N·(1 − N/K)       K: taşıma kapasitesi
```

### 5.2 Taşıma kapasitesinin enerji bütçesinden tahmini

Dengede (dN/dt ≈ 0) besin akışı kişi başı harcamayı karşılar:

```
λ·e_besin ≈ N*·(c̄ + üreme yatırımı)     ⇒    N* ≈ λ·e_besin / c̄_toplam
```

λ = 2,5/s, e = 25 ve V0.2'nin yavaş ağlarında c̄ ≈ 1,1 E/s için kaba üst sınır
N* ≲ 57. İsraf ve üreme kayıpları bunu düşürür.

**Üreme verimliliğinin üst sınırı:** her doğum (40 aktarılan + 10 kayıp) = 50
enerji = 2 besin ister. Yani 1 000 besin en fazla 500 doğum üretebilir;
metabolizma bunu ciddi biçimde azaltır. Ölçüt `births_per_1000_food` bu
oranın gerçekleşen değeri.

### 5.3 Nesil süresi

Bir yavru 40 enerjiyle doğar. Üreyebilmek için hem yaş ≥ 30 s olmalı, hem de
90 enerjiye ulaşmalıdır:

```
T_nesil ≈ max(30 s, (90 − 40)/net_alım_hızı)
```

### 5.4 Demografik stokastiklik ve yok oluş

Küçük popülasyonlarda rastlantı belirleyicidir. Doğrusal doğum-ölüm sürecinde
N bireyden başlayan bir popülasyonun **sonunda** yok olma olasılığı:

```
P(yok oluş) = (d/b)^N          (b > d iken; b ≤ d ise 1)
```

Bu "kumarbazın iflası" problemidir. N küçüldükçe risk hızla artar. Yok oluş
**yutucu** bir durumdur: popülasyon 0'a inince bir daha çıkamaz. Bu yüzden
V0.3 yeni canlı eklemez; yok oluş geçerli bir deney sonucudur.

## 6. Shannon entropisi ve etkin soy sayısı

*Kod: `evolution_stats.shannon_entropy`, `effective_number`*

Popülasyonda S farklı kurucu soy ve bunların payları pᵢ olsun:

```
H = −Σᵢ pᵢ · ln pᵢ          (0·ln 0 = 0 kabul edilir)
```

- H = 0: tek soy kalmış (tam belirlilik).
- H = ln S: bütün soylar eşit payda (en büyük belirsizlik).
- **Yorum:** popülasyondan rastgele seçilen bir bireyin soyunu tahmin etmek
  için gereken ortalama bilgi (nat cinsinden).

**Etkin soy sayısı** (Hill sayısı, q = 1): `D = e^H`. "Bu çeşitlilik kaç tane
eşit paylı soya denk?" sorusunun cevabı. 30 eşit kurucu: H = ln 30 ≈ 3,40,
D = 30.

**Sürüklenme soyları azaltır.** Seçilim olmasa bile her soyun payı rastgele
yürür ve sonunda biri sabitlenir (fikse olur). Bu nedenle soy entropisinin
zamanla düşmesi tek başına seçilim kanıtı değildir. Kontrol koşuluyla
karşılaştırmak gerekir.

## 7. Genetik çeşitlilik

*Kod: `evolution_stats.rms_pairwise_distance`*

M genomun **ortalama kare ikili uzaklığı** tüm M² çifti gezmeden, kovaryansın
izinden (trace) hesaplanabilir:

```
(1/M²) Σᵢ Σⱼ |gᵢ − gⱼ|²  =  (2/M) Σᵢ |gᵢ − ḡ|²  =  2·iz(Cov)
```

**Kanıt.** `gᵢ − gⱼ = (gᵢ − ḡ) − (gⱼ − ḡ)` yazıp karesini açalım:

```
|gᵢ − gⱼ|² = |gᵢ − ḡ|² + |gⱼ − ḡ|² − 2(gᵢ − ḡ)·(gⱼ − ḡ)
```

i ve j üzerinden toplayınca son terim `−2·(Σᵢ(gᵢ − ḡ))·(Σⱼ(gⱼ − ḡ)) = 0` olur,
çünkü sapmaların toplamı sıfırdır. Geriye `2M·Σᵢ|gᵢ − ḡ|²` kalır; M²'ye bölünce
sonuç çıkar. ∎

Bu hesap O(M²·d) yerine **O(M·d)** zaman alır. Rapordaki "genetik
çeşitlilik", RMS ikili uzaklığıdır: `√(2·iz(Cov))`.

**Sayısal ayrıntı:** varyans kaydırmaya değişmez. Önce ilk genomu çıkarmak
(`G − G[0]`) özdeş genomlarda **tam** 0 verir ve yuvarlama hatasını azaltır.

### 7.1 Uyarı: genetik mesafe ≠ işlevsel fark

Bir MLP'nin gizli nöronlarının sırasını değiştirmek (W₁'in satırları ve W₂'nin
sütunları birlikte) **aynı fonksiyonu** verir. 8 gizli nöron için 8! = 40 320
eşdeğer genom vardır. tanh tek fonksiyon olduğundan bir nöronun giriş ve çıkış
ağırlıklarının işaretini birlikte çevirmek de fonksiyonu değiştirmez; bu
2⁸ kat daha eşdeğer genom demek. İki genom genetik olarak "uzak" olup aynı
davranabilir. Bu yüzden genotip çeşitliliğinin yanında **fenotip** ölçümleri
(RI, hız) de raporlanıyor. Ancak V0.3'te bütün soylar ortak bir atadan
(s2 ya da aynı başlangıç noktası) geldiği için bu simetrilerin etkisi sınırlı.

## 8. Evrimsel oyun teorisine giriş

### 8.1 Oyun, strateji, getiri

İki strateji düşünelim. **Bencil (B):** tokken de yer. **Ölçülü (Ö):**
tokken yemez, besini bırakır. Bir besin için tok bir B ya da Ö ile aç bir
rakip karşılaşıyor. Getiriler (yaklaşık faydalı enerji):

| | rakip aç ve yakında |
|---|---|
| Tok birey **yer** (B) | kendisi +c (ör. E = 80'de +20 faydalı), rakip 0 |
| Tok birey **yemez** (Ö) | kendisi 0, rakip +b (aç rakip için +25) |

### 8.2 Evrimsel kararlı strateji (ESS)

Maynard Smith'in tanımına göre, S stratejisi bir ESS'dir eğer her mutant
strateji T için:

```
E(S, S) > E(T, S)      ya da      [ E(S, S) = E(T, S)  ve  E(S, T) > E(T, T) ]
```

E(X, Y): Y'lerden oluşan bir popülasyonda X oynayanın getirisi. Basitçe:
çoğunluk S oynarken nadir bir T mutantı daha iyi yapamıyorsa S kararlıdır.

Akrabalık yokken: Ö popülasyonunda bir B mutantı tok olduğunda yiyip +c alır.
Ö'lerin bıraktığı besinlerden de yararlanır. Dolayısıyla `E(B, Ö) > E(Ö, Ö)` ve
**Ö bir ESS değildir.** B ise ESS'dir: B popülasyonunda bir Ö mutantı yalnızca
kaybeder.

### 8.3 Akrabalıkla: Hamilton kuralı

Rakibin akrabalık katsayısı r ise (r = 1 klon, 0,5 kardeş, ≈ 0 yabancı),
"kapsayıcı uyum" (inclusive fitness) hesabında rakibin kazancı r ağırlığıyla
sayılır. Bırakmak şu durumda avantajlıdır:

```
r · b > c        ⇒        r > c/b ≈ 20/25 = 0,8
```

**Nicel öngörü:**

- V0.2'de klonlar vardı (r = 1 > 0,8), bu yüzden kısıtlama seçilebildi.
- V0.3'te komşular çoğunlukla akraba değil. Yavrular ebeveynin yanına doğduğu
  için yerel r biraz yüksek olabilir, ama 0,8'e ulaşması beklenmez.
- Bu yüzden H1: **kısıtlama aşınır**.

Bu, H1'in matematiksel gerekçesidir. c ve b sabit değil, enerji durumuna
bağlı; hesap bir büyüklük mertebesi tahmini.

### 8.4 Replikatör dinamiği

x_B, B stratejisinin sıklığı olsun. Uyumu ortalamadan yüksek olan strateji
yayılır:

```
ẋ_B = x_B·(f_B − f̄),     f̄ = x_B f_B + x_Ö f_Ö
```

Sabit noktalar x = 0, x = 1 ve (varsa) iç denge. Kararlılıkları, sabit
noktadaki türevin işaretinden okunur. Deney B'deki strateji paylarının zaman
eğrileri bu dinamiğin stokastik ve mekânsal bir örneği.

## 9. Genotip ve fenotip

| | Genotip | Fenotip |
|---|---|---|
| AETHER'de | Genom vektörü (83 ağırlık + θ + fiziksel genler) | Davranış (dönüş, itki, yeme), görüş menzili, hız, bazal maliyet |
| Kalıtılan | ✓ (kopya + mutasyon) | ✗ (her yaşamda genotipten yeniden üretilir) |
| Seçilimin gördüğü | ✗ | ✓ (hayatta kalma ve üreme fenotipe bağlı) |

**Genotip → fenotip haritası:**

- **Çoka-bir:** permütasyon ve işaret simetrileri (§7.1), ayrıca davranışı
  etkilemeyen "nötr" ağırlık değişimleri.
- **Pleiotropi:** tek bir ağırlık birden çok davranışı etkiler (W₁ satırı
  hem dönüşü hem yemeyi besler).
- **Tepki normu (reaction norm):** fenotip, çevrenin (burada iç enerji
  durumunun) bir fonksiyonu olarak tanımlanır. RI tam olarak bir tepki
  normunun eğimidir: `A(g, E)` fonksiyonunun E = 0,3 ile 0,95 arasındaki farkı.

**Fiziksel genler** (isteğe bağlı) haritaya **maliyetli takaslar** ekler. Her
fayda bir bedelle gelir (`genome.trait_phenotype`; `test_trait_costs_prevent_free_lunch`):

```
görüş: R = R₀ e^g,  bazal += c_s((R/R₀)² − 1)    algılanan alan ∝ R²
motor: a = a₀ e^g,  bazal += c_m(a/a₀ − 1)       güç bakımı
metabolizma: c₀' = c₀ e^g,  a ×= e^g             aerobik kapasite: tutumluluk ⇔ zayıflık
taban:       bazal ≥ c₀ e⁻¹ ≈ 0,37·c₀            organ küçültmek yaşamı bedava yapamaz
```

**Neden taban?** Üç terim de genle tekdüze arttığı için en ucuz köşe, bütün
genlerin −1 olduğu noktadır: `c₀e⁻¹ + c_s(e⁻² − 1) + c_m(e⁻¹ − 1) ≈ 0,005·c₀`.
Bu, normalin 200'de 1'i kadar maliyetle yaşamak demektir ve seçilimin hemen
bulacağı bir "bedava öğle yemeği" açığıdır. Taban, küçük organların iadesini
metabolizma geninin kendi alt sınırında keser.

## 10. İstatistik: oranlar, etki büyüklüğü, analiz birimi

**Wilson güven aralığı** (`evolution_stats.wilson_interval`). Yok oluş
olasılığı p̂ = k/n bir orandır. Normal yaklaşım `p̂ ± 1,96√(p̂(1−p̂)/n)`,
p̂ = 0 iken sıfır genişlikli saçma bir aralık verir. Wilson aralığı
`|p̂ − p| ≤ z·√(p(1−p)/n)` eşitsizliğini p için çözerek bulunur:

```
merkez = (p̂ + z²/2n) / (1 + z²/n),    yarıçap = z·√(p̂(1−p̂)/n + z²/4n²) / (1 + z²/n)
```

0/30 için üst sınır ≈ %11,4 olur: "hiç görmedik" demek "imkânsız" demek değildir.

**Etki büyüklüğü** d_z = d̄ / s_d (eşleştirilmiş). Kabaca 0,2 küçük, 0,5 orta,
0,8 büyük. GA bir farkın **var olup olmadığını**, d_z ise **ne kadar büyük**
olduğunu söyler. 30 seed'le çok küçük bir fark da anlamlı çıkabilir.

**Analiz birimi.** Aynı koşudaki canlılar aynı besin havuzunu paylaşır ve aynı
soy ağacından gelir; bağımsız değildirler. Her koşu tek bir gözlemdir
(bkz. sahte tekrar, MATEMATIK_V02 §9.3). Örneğin "yaşam süresi ile yavru sayısı
arasındaki ilişki" önce **her koşunun içinde** Spearman ρ olarak hesaplanır,
sonra 30 ρ değerinin ortalaması ve GA'sı raporlanır.

**Spearman ρ:** değerlerin yerine sıralarını kullanan Pearson korelasyonu.
Monoton ama doğrusal olmayan ilişkileri yakalar ve aykırı değerlere dayanıklıdır.

## 11. Varsayımlar ve sınırlar

| Varsayım | Sonucu | Gelecekte |
|---|---|---|
| Eşeysiz üreme, çaprazlama yok | Rekombinasyon yok; faydalı mutasyonlar aynı soyda birleşmek zorunda | Çaprazlama (V0.3+) |
| Bağımsız gen başına mutasyon | Korelasyonlu mutasyon yok | Yapısal mutasyonlar |
| Yaşlanma yok | Nesil değişimi yalnızca açlıkla | Yaşlanma/ölüm oranı geni |
| Üreme kararı otomatik (eşik) | Beyin üremeyi kontrol etmiyor | "Üre" çıkışı (V0.4 adayı) |
| Strateji türü mutasyona uğramaz | Tür değişimi yok | Tür geçiş mutasyonu |
| Kapasite sınırı | Gizli bir seçici olabilir | Kapasite deneyi ölçüyor |
| Kısa evrimsel süre (~30–60 nesil/saat) | Seçilim tepkisi küçük kalabilir | Daha uzun koşular (checkpoint destekli) |
