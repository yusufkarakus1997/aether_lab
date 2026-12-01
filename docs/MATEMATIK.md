# AETHER V0.1 — Matematiksel Temeller

Bu belge, koddaki her önemli algoritmanın **neden** öyle yazıldığını açıklar.
Her bölümün başında ilgili dosya ve fonksiyon yazıyor; kodu bu belgeyle yan yana
okumak en verimli yol.

İçindekiler

1. [Zaman: sürekli sistemi ayrık adımlarla çözmek](#1-zaman-sürekli-sistemi-ayrık-adımlarla-çözmek)
2. [Hareket modeli: tek tekerlek (unicycle)](#2-hareket-modeli-tek-tekerlek-unicycle)
3. [Açılar ve vektörler](#3-açılar-ve-vektörler)
4. [Algılama: görüş konisi](#4-algılama-görüş-konisi)
5. [Davranış: kural tabanlı beyin](#5-davranış-kural-tabanlı-beyin)
6. [Çarpışma: kısıt projeksiyonu](#6-çarpışma-kısıt-projeksiyonu)
7. [Enerji bütçesi](#7-enerji-bütçesi)
8. [Besin: Poisson süreci ve doyumlu büyüme](#8-besin-poisson-süreci-ve-doyumlu-büyüme)
9. [Rastgelelik ve determinizm](#9-rastgelelik-ve-determinizm)
10. [Hayatta kalma analizi: Kaplan–Meier](#10-hayatta-kalma-analizi-kaplanmeier)
11. [Hesaplama karmaşıklığı](#11-hesaplama-karmaşıklığı)
12. [Gözlenen kendiliğinden davranışlar ve açık sorular](#12-gözlenen-kendiliğinden-davranışlar-ve-açık-sorular)

---

## 1. Zaman: sürekli sistemi ayrık adımlarla çözmek

*Kod: `physics.integrate_motion`, `world.World.time`, `app.App.steps_per_frame`*

Fiziksel dünya sürekli zamanda değişir. Bunu bir diferansiyel denklemle yazarız:

```
ẋ = f(x, u)        x: durum, u: kontrol girdisi, ẋ = dx/dt
```

Bilgisayar sürekli zamanı doğrudan işleyemez. Bu yüzden zamanı Δt uzunluğunda
adımlara böleriz: `t_n = n·Δt`.

### 1.1 Euler yöntemleri

Türevin tanımından yola çıkalım: `ẋ ≈ (x_{n+1} − x_n)/Δt`. Bunu yeniden düzenlersek
**açık (explicit) Euler** yöntemini elde ederiz:

```
x_{n+1} = x_n + Δt · f(x_n)
```

Taylor açılımından `x(t+Δt) = x(t) + Δt·ẋ + ½Δt²·ẍ + …` geldiği için her adımın
yerel hatası O(Δt²), toplam (global) hatası O(Δt)'dir. Yani Δt'yi yarıya
indirmek hatayı da yaklaşık yarıya indirir.

Biz **yarı-örtük (semi-implicit, symplectic) Euler** kullanıyoruz: önce hızı
güncelliyoruz, sonra konumu *yeni* hızla:

```
v_{n+1} = v_n + Δt·(a_n − k·v_n)
p_{n+1} = p_n + Δt·v_{n+1}·u(θ_{n+1})
```

Maliyeti açık Euler ile aynı. Farkı salınımlı sistemlerde ortaya çıkar (yay,
yörünge, sarkaç): açık Euler'de enerji her adımda biraz artar ve sistem
"patlar"; yarı-örtük Euler'de ise enerji sınırlı kalır. V0.1'de sürtünme
olduğu için fark küçük, ama ileride yay benzeri kuvvetler eklendiğinde doğru
alışkanlık hazır olacak.

### 1.2 Kararlılık

Sürtünmeyi tek başına düşünelim: `v̇ = −k·v`. Euler adımı şöyle olur:

```
v_{n+1} = (1 − kΔt)·v_n     ⇒     v_n = (1 − kΔt)^n · v_0
```

- `|1 − kΔt| < 1`, yani `0 < kΔt < 2` ise çözüm sönümlenir (**kararlı**).
- `1 < kΔt < 2` aralığında çarpan negatiftir, hız her adımda işaret değiştirir.
  Bu sayısal bir yapaydır, fiziksel bir karşılığı yoktur.
- Bizde `kΔt = 1.5 × (1/30) = 0.05`, rahatça güvenli bölgedeyiz.
  `SimConfig.__post_init__` bu yüzden `drag·dt < 1` koşulunu kontrol ediyor.

### 1.3 Kapalı form ve sürekli limit

Sabit itki a altında `v_{n+1} = (1 − kΔt)·v_n + aΔt` bir doğrusal yinelemedir.
Sabit noktası `v* = (1 − kΔt)v* + aΔt` denkleminden `v* = a/k` çıkar.
Sabit noktadan sapma her adımda (1 − kΔt) ile çarpılır:

```
v_n = v* + (v_0 − v*)·(1 − kΔt)^n
```

`n = t/Δt` koyup Δt → 0 limitini alırsak, e'nin tanımı olan
`lim (1 − x/n)^n = e^{−x}` kullanılarak sürekli çözüm bulunur:

```
v(t) = v* + (v_0 − v*)·e^{−kt}
```

`test_velocity_matches_discrete_closed_form` testi, kodun ayrık formülü
**12 basamak hassasiyetle** tuttuğunu ve sürekli çözümden %2'den az saptığını
doğruluyor. Kodu, bir matematik ifadesini test eden bir deney olarak düşünebilirsin.

### 1.4 Neden Δt sabit? (determinizm)

Oyunlarda Δt'yi genellikle "son kareden bu yana geçen süre" alırlar. Biz bunu
**yapmıyoruz**, çünkü:

1. Kare süresi makineye, yüke ve ana göre değişir. Değişken Δt aynı seed'le
   bile farklı sonuç verir.
2. Kayan nokta aritmetiği birleşmeli (associative) değildir:
   `(a + b) + c ≠ a + (b + c)`. 10 adımda 0.1 ilerlemek ile 1 adımda 1.0
   ilerlemek bit düzeyinde farklı sonuç üretir.

Bu yüzden **hız ayarı Δt'yi değil, kare başına atılan adım sayısını**
değiştirir:

```
kare başına adım = hız / (FPS · Δt)
```

1× hızda 60 FPS ile kare başına 0.5 adım düşer. Kesirli kısmı bir
biriktirici (accumulator) tutar. `test_speed_independence_chunked_runs` testi,
600 adımı tek seferde veya 1, 7, 32, 64… gibi parçalar halinde atmanın aynı
sonucu verdiğini doğruluyor.

Benzer bir nedenle zaman `t += Δt` ile biriktirilmiyor, `t = n·Δt` ile
hesaplanıyor. 1/30 ikili sistemde tam olarak temsil edilemez; her toplama
küçük bir yuvarlama hatası ekler ve bu hata adım sayısıyla birlikte büyür.

---

## 2. Hareket modeli: tek tekerlek (unicycle)

*Kod: `physics.integrate_motion`*

Durum: konum `p = (x, y)`, yönelim `θ`, ileri hız `v ≥ 0`.
Kontrol (beynin çıktısı): ileri itki `a`, dönüş hızı `ω`.

```
θ̇ = ω
v̇ = a − k·v
ẋ = v·cos θ
ẏ = v·sin θ
```

### 2.1 Holonomik olmayan kısıt

Son iki denklemden şu sonuç çıkar:

```
ẋ·sin θ − ẏ·cos θ = 0
```

Bu, canlının **yana doğru hızının sıfır** olduğunu söyler. Canlı yalnızca
baktığı yöne gidebilir, tıpkı bir araba, bisiklet ya da diferansiyel sürüşlü bir
robot gibi. Bu kısıt hızlar üzerinde tanımlıdır ve konum cinsinden
integrallenemez. Bu yüzden ona "holonomik olmayan" (non-holonomic) deriz.
Sonucu: canlı her konuma ulaşabilir, ama her yöne anında gidemez. Arabayla
paralel park etmenin zor olmasının sebebi de budur.

**Robotik bağlantısı:** Tekerlekleri arası mesafe L olan bir diferansiyel sürüşlü
robotta tekerlek hızları v_L ve v_R ise

```
v = (v_R + v_L)/2         ω = (v_R − v_L)/L
```

Yani bizim (v, ω) modelimiz, iki motorlu bir robotun doğrudan soyutlaması.
İleride beyin çıktısını (v_L, v_R) yapmak tek satırlık bir değişiklik.

### 2.2 Terminal hız ve zaman sabiti

`v̇ = 0` koyunca `v* = a/k` bulunur. `a_max = 120`, `k = 1.5` değerleriyle
`v* = 80 birim/s`, yani hız üst sınırı fizikten **kendiliğinden** çıkıyor.
`max_speed` yalnızca bir emniyet sınırı.

`τ_v = 1/k ≈ 0.67 s` hız zaman sabitidir. Canlı bu sürede hedef hızının
%63'üne (1 − e⁻¹), 3τ_v ≈ 2 saniyede ise %95'ine ulaşır.

### 2.3 Minimum dönüş yarıçapı

Sabit v ve ω ile hareket eden bir cisim, yarıçapı şu olan bir daire çizer:

```
r = v / ω
```

`v = 80`, `ω_max = 4 rad/s` için `r_min = 20` birim. Bu sayı §5.2'deki
"yörünge tuzağını" anlamak için gerekli.

### 2.4 Eyleyici doygunluğu (actuator saturation)

`integrate_motion` itkiyi `[−a_max, a_max]`, dönüşü `[−ω_max, ω_max]`
aralığına kırpar. Bu işlem bilerek beyinde değil fizikte yapılıyor: gerçek
bir motorun torku sınırlıdır ve kontrolcü ne isterse istesin bu sınırı aşamaz.
V0.2'de sinir ağı istediği kadar büyük sayılar üretebilir, ama fizik yine de
bozulmaz.

---

## 3. Açılar ve vektörler

*Kod: `physics.wrap_angle`, `sensors.nearest_visible`, `physics.resolve_walls`*

### 3.1 Açı sarma

θ ile θ + 2πk aynı yönü gösterir. Açılar arasındaki farkın anlamlı olması
için her açıyı tek bir aralığa indiririz:

```
wrap(a) = ((a + π) mod 2π) − π     ∈ [−π, π)
```

Örnek: 350° ile 10° arasındaki fark ham olarak 340° çıkar, ama doğru cevap
−20°'dir. Sarma olmadan bir canlı "biraz sağa dön" yerine neredeyse tam tur
atardı.

### 3.2 İç çarpım, dış çarpım ve atan2

Canlının yön vektörü `u = (cos θ, sin θ)`, hedefe giden vektör `d = q − p`
olsun:

```
u · d = ux·dx + uy·dy = |u||d| cos α      (iç çarpım)
u × d = ux·dy − uy·dx = |u||d| sin α      (2B dış çarpım, bir skaler)
```

Buradan işaretli açı tek adımda elde edilir:

```
α = atan2(u × d, u · d)     ∈ (−π, π]
```

- `atan(y/x)` yerine `atan2(y, x)` kullanıyoruz, çünkü atan yalnızca
  (−π/2, π/2) aralığında değer verir. x'in işaretini kaybettiği için çeyrek
  bilgisi de kaybolur, x = 0'da ise tanımsızdır. atan2 dört çeyreği de doğru
  ayırır.
- `atan2(dy, dx) − θ` yazıp sonucu sarmak da mümkündü. Ama dot/cross formu
  çıkarma ve sarma adımını hiç gerektirmez, sonuç doğrudan doğru aralıkta gelir.
- İşaret kuralı: α > 0 hedefin **solda** (saat yönü tersi), α < 0 hedefin
  **sağda** olduğunu gösterir. Standart matematik yönü budur.

### 3.3 Yansıma formülü

Duvar normali n (birim vektör) olsun. u'yu n'ye paralel ve dik iki bileşene
ayıralım:

```
u = (u·n)n + u⊥
```

Ayna yansıması paralel bileşeni ters çevirir, dik bileşeni korur:

```
u' = −(u·n)n + u⊥ = u − 2(u·n)n
```

Dikey duvarda `n = x̂` alınırsa `u' = (−cos θ, sin θ) = (cos(π−θ), sin(π−θ))`
olur, yani `θ' = π − θ`. Yatay duvarda `θ' = −θ`. Köşede iki yansıma art arda
uygulanır ve `θ' = θ − π` çıkar: canlı geri döner.

### 3.4 Ekran koordinatları

Simülasyon matematik eksenlerini kullanır (y yukarı doğru artar). Pygame'de
ise y aşağı doğru artar. Dönüşümü yalnızca renderer yapar:
`sy = oy + s·(H − y)`. Bu sayede fizik kodu ekran ayrıntılarından tamamen
bağımsız kalır.

---

## 4. Algılama: görüş konisi

*Kod: `sensors.nearest_visible`, `sensors.sense`*

Bir hedef q'nun **görünür** sayılması için iki koşulun birlikte sağlanması gerekir:

```
|d| ≤ R      ve      |α| ≤ φ/2          (R = 130, φ = 120°)
```

Koninin alanı `A = (φ/2)·R² ≈ 17 700 birim²`, dünyanın alanı ise
700 000 birim². Yani bir canlı bir anda dünyanın yaklaşık **%2.5'ini** görür.
Algılama kısıtlı. Kıtlığın ve rekabetin kaynağı da bu.

### 4.1 Vektörleştirme: yayınlama (broadcasting)

```python
d = targets[None, :, :] - origins[:, None, :]    # (1,M,2) − (N,1,2) → (N,M,2)
```

Tek satırda tüm N×M gözlemci-hedef çifti için fark vektörü hesaplanır.
Görünmeyen çiftlerin mesafesini `inf` yapıp `argmin` alınca en yakın görünür
hedef bulunur. Eşit mesafede `argmin` her zaman ilk indeksi döndürür, bu da
sonucun deterministik olmasını sağlar.

### 4.2 Ölçeklenme

Hem zaman hem bellek O(N·M). 30 canlı ve 100 besin için 3 000 çift var, bu
ihmal edilebilir. Ama N = 10 000 olunca çift sayısı 10⁸'e çıkar, bu da hem
bellek hem süre açısından imkânsız hale gelir. O noktada **uzamsal ızgara
(spatial hashing)** kullanılır: dünya R boyutunda hücrelere bölünür ve her canlı
yalnızca kendi hücresine ve 8 komşu hücreye bakar. Maliyet yaklaşık O(N·k)'ye
iner (k: komşu hücrelerdeki ortalama nesne sayısı). V0.1'de buna gerek yok;
gereksiz karmaşıklıktan kaçınıyoruz.

---

## 5. Davranış: kural tabanlı beyin

*Kod: `brain.RuleBrain.decide`*

Üç davranış katmanı üst üste biniyor. Algıdan eyleme giden bu doğrudan
eşleme, Braitenberg araçları ve Reynolds'un yönlendirme (steering)
davranışlarıyla aynı ailedendir.

### 5.1 Besin arama: orantısal (P) kontrol

Hata `e = α` (besine olan açı), kontrol sinyali `ω = K_p · e`.

Besin sabit ve uzaksa `α̇ ≈ −ω` olur. Buradan:

```
α̇ = −K_p · α     ⇒     α(t) = α₀ · e^{−K_p t}
```

Açı hatası üstel olarak sıfıra iner. Zaman sabiti `1/K_p = 1/3 s`.
Doygunluk açısı `ω_max/K_p = 4/3 rad ≈ 76°`. Görüş konisinin yarısı 60°
olduğundan, görülen her besin için kontrol doğrusal bölgede kalır.

Neden PID değil? I (integral) terimi kalıcı hatayı giderir, ama bizde
kalıcı hataya yol açan bir bozucu (rüzgâr, akıntı) yok. D (türev) terimi aşmayı
(overshoot) azaltır, ama P tek başına yeterince iyi çalışıyor. Gerektiğinde
bunları eklemek ileride iyi bir alıştırma olur.

### 5.2 Varış davranışı: `a = a_max · max(0, cos α)`

Sorun: §2.3'e göre canlının bir minimum dönüş yarıçapı var. Besin, canlının
sağındaki veya solundaki r_min yarıçaplı dönüş çemberinin **içinde** kalırsa,
canlı sabit hızla gittiği sürece besine asla ulaşamaz. Etrafında sonsuza dek
döner. Bu, "yörünge tuzağı" denen klasik bir non-holonomik problemdir.

Çözüm: hedef yana düştükçe yavaşlamak.

- α = 0 (besin tam önde): `cos α = 1`, tam itki.
- α = 60° (görüş kenarı): yarım itki.
- α ≥ 90°: itki sıfır. Hız sürtünmeyle düşer, `r_min = v/ω_max` küçülür ve
  besin dönüş çemberinin dışına çıkar.

### 5.3 Gezinme: Ornstein–Uhlenbeck süreci

Besin görmeyen canlı rastgele dolaşır, ama bu rastgeleliğin **yumuşak**
olması gerekir. Dönüş hızı için bir stokastik diferansiyel denklem (SDE)
kullanıyoruz:

```
dω = −(ω/τ)·dt + σ·dW
```

- `−ω/τ` terimi ω'yu sıfıra doğru çeker (ortalamaya dönüş).
- `σ·dW` terimi rastgele itmeler ekler. W bir **Wiener süreci**dir
  (Brown hareketi): artımları bağımsızdır ve `ΔW ~ N(0, Δt)` dağılır.

**Neden √Δt?** Wiener sürecinde varyans zamanla doğrusal büyür:
`Var(W_t) = t`. Bu yüzden standart sapma `√Δt` ile ölçeklenir. Gürültüyü
`σ·Δt·ξ` diye yazsaydık, Δt → 0 limitinde gürültü tamamen kaybolurdu.

**Euler–Maruyama ayrıklaştırması:**

```
ω_{n+1} = ρ·ω_n + σ√Δt·ξ_n,       ρ = 1 − Δt/τ,    ξ_n ~ N(0, 1)
```

**Durağan varyansın türetilmesi.** ω_n ile ξ_n bağımsız olduğu için
varyanslar toplanır:

```
Var(ω_{n+1}) = ρ²·Var(ω_n) + σ²Δt
```

Durağanlıkta `Var(ω_{n+1}) = Var(ω_n) = V` olur:

```
V = ρ²V + σ²Δt   ⇒   V = σ²Δt / (1 − ρ²) = σ²τ / (2 − Δt/τ)   →   σ²τ/2   (Δt → 0)
```

**Otokorelasyon:** `corr(ω_n, ω_{n+m}) = ρ^m ≈ e^{−mΔt/τ}`. Canlının dönüş
eğilimi yaklaşık τ = 1 saniye boyunca "hatırlanır".

Sayısal olarak: σ = 1.5, τ = 1 için tipik dönüş hızı `√V ≈ 1.06 rad/s ≈ 61°/s`.

`test_wander_ou_statistics` testi 5 000 canlıyla bu iki formülü
(varyans ve otokorelasyon) deneysel olarak doğruluyor.

**Neden beyaz gürültü (her adım bağımsız) değil?** Beyaz gürültüde canlı
titrer. Daha kötüsü, davranış Δt'ye bağlı hale gelir: Δt'yi değiştirmek
canlının yürüyüşünü de değiştirir. OU sürecinde ise τ fiziksel anlamı olan bir
parametredir ve davranış Δt'den bağımsızdır.

### 5.4 Komşudan kaçınma

```
ω −= K_avoid · sign(α_n) · (1 − d_n/d_avoid)
```

Komşu soldaysa (α_n > 0) sağa, sağdaysa sola dönülür. Şiddet mesafeyle
doğrusal artar: `d = d_avoid` iken 0, temas anında `K_avoid`. Kaçınma terimi
diğer terimlere **eklenir**, onların yerine geçmez. Böylece canlı besine
yönelirken bile çarpışmadan kaçınabilir.

---

## 6. Çarpışma: kısıt projeksiyonu

*Kod: `physics.resolve_creature_collisions`*

Her canlı çifti için bir eşitsizlik kısıtı yazarız:

```
C_ij = |p_i − p_j| − 2r ≥ 0
```

Kısıt ihlal edildiğinde, yani örtüşme `δ = 2r − d > 0` olduğunda, kısıtı
**en küçük toplam konum değişikliğiyle** yeniden sağlarız. Kısıtın gradyanı
`∇_{p_i} C = n_ij = (p_i − p_j)/d`. Eşit kütlelerde optimal düzeltme şöyledir:

```
Δp_i = +(δ/2)·n_ij        Δp_j = −(δ/2)·n_ij
```

- **Kütle merkezi korunur:** `Δp_i + Δp_j = 0`. Bunu bir test doğruluyor.
- Bu yöntem, Müller ve arkadaşlarının (2007) *Position Based Dynamics*
  yönteminin en basit hali (Müller, M., Heidelberger, B., Hennix, M. & Ratcliff, J.,
  *J. Vis. Commun. Image Represent.* 18: 109–118, doi:10.1016/j.jvcir.2007.01.005;
  künye V0.5'te doğrulandı). Kuvvet ve ivme hesaplamak yerine konumu doğrudan
  düzeltmek, sert (rijit) temaslarda çok daha kararlı çalışır.

### 6.1 Jacobi ve Gauss–Seidel

Bir çifti düzeltmek, başka bir çiftte yeni bir örtüşme yaratabilir. Bu yüzden
düzeltme birkaç kez tekrarlanır (iterasyon). İki yol var:

| | Gauss–Seidel | Jacobi (bizim) |
|---|---|---|
| Güncelleme | çiftler sırayla, her biri öncekinin sonucunu görür | tüm çiftler aynı anda, eski konumlardan |
| Yakınsama | daha hızlı | daha yavaş |
| Sıra bağımlılığı | var (çift sırası sonucu değiştirir) | **yok** |
| Vektörleştirme | zor (sıralı döngü) | kolay (tek matris işlemi) |

Jacobi'yi seçtik, çünkü simetrik, sıradan bağımsız ve NumPy'da tek ifadeyle
yazılabiliyor. 30 canlı için 2 iterasyon yeterli.

### 6.2 Tekil durum

Konumlar tam olarak çakışırsa (d = 0), n = d/|d| ifadesi 0/0 olur ve NaN
üretir. Bunu önlemek için böyle bir çiftte deterministik bir yön seçiliyor
(+x̂). `test_collision_coincident_points_no_nan` bunu sınıyor.

---

## 7. Enerji bütçesi

*Kod: `energy.py`*

```
dE/dt = −(c₀ + c₁·v²) + (yenen besin enerjisi)
```

### 7.1 Neden v²?

Sabit hızda sürtünme kuvveti `F = k·m·v`'dir. Bu kuvveti yenmek için gereken
güç `P = F·v = k·m·v²` olur. Yani hareket maliyetinin hızın karesiyle artması
keyfi bir seçim değil, fizikten geliyor.

| Durum | v | Harcama (enerji/s) |
|---|---|---|
| Durağan | 0 | 1.00 |
| Seyir (besin görmezken) | ≈ 33 | 1.44 |
| Ekonomik hız (aşağıda) | 50 | 2.00 |
| Tam hız (besine koşarken) | 80 | 3.56 |

### 7.2 En ekonomik hız

Birim **mesafe** başına enerji maliyeti:

```
J(v) = (c₀ + c₁v²) / v = c₀/v + c₁v
```

Türevini sıfıra eşitleyelim: `dJ/dv = −c₀/v² + c₁ = 0`. Buradan:

```
v_opt = √(c₀/c₁) = √(1 / 4·10⁻⁴) = 50 birim/s,       J(v_opt) = 2√(c₀c₁) = 0.04
```

Yavaş gitmek de pahalıdır (bazal maliyet daha uzun süre ödenir), hızlı gitmek
de (v² terimi büyür). Bizim seyir hızımız (~33) ve koşu hızımız (80) bu
optimumun iki yanında kalıyor. **V0.3'te evrim bu optimumu kendiliğinden
bulabilecek mi?** Takip etmeye değer bir soru.

### 7.3 Açlık süresi sınırları

Besin yoksa enerji `E(t) = E₀ − ∫(c₀ + c₁v²)dt` olur. Harcama hızı
`[c₀, c₀ + c₁v²_max]` aralığında olduğu için ölüm anı T şu sınırlar içinde kalır:

```
E₀ / (c₀ + c₁v²_max)  ≤  T  ≤  E₀ / c₀           (E₀ ∈ [50, 80]  ⇒  14 s ≤ T ≤ 80 s)
```

`test_starvation_matches_analytic_bounds` simülasyonun bu analitik sınırlar
içinde kaldığını doğruluyor.

### 7.4 `np.add.at`

`energy[idx] += 25` ifadesinde `idx = [3, 3]` olursa NumPy 3 numaralı
canlıya **yalnızca bir kez** ekleme yapar. Sebebi, işlemin önce
`energy[idx] + 25` sonucunu hesaplayıp sonra tamponlu bir atama yapması.
`np.add.at` ise tamponsuz çalışır ve tekrar eden indeksleri doğru biçimde toplar.
Bir canlı aynı adımda iki besin yerse bu fark gerçekten önemli; bunun için de
bir test var.

---

## 8. Besin: Poisson süreci ve doyumlu büyüme

*Kod: `food.FoodField`*

### 8.1 Poisson süreci

Bir olay sürecinin "Poisson süreci" olması için şu koşullar gerekir:

- Ayrık zaman aralıklarındaki olay sayıları birbirinden bağımsızdır.
- Kısa bir dt aralığında bir olay olma olasılığı `λ·dt`'dir, iki olay olma
  olasılığı ise ihmal edilebilir (o(dt)).

Bu varsayımlardan, Δt süresindeki olay sayısının Poisson dağılımı izlediği çıkar:

```
P(k) = (λΔt)^k · e^{−λΔt} / k!          E[k] = Var[k] = λΔt
```

**Ortalamanın varyansa eşit olması** Poisson dağılımının parmak izidir.
`test_spawn_counts_are_poisson` testi 20 000 örnekle bunu doğruluyor. Ardışık
olaylar arasındaki bekleme süreleri ise üstel dağılır: `P(T > t) = e^{−λt}`.

### 8.2 Doyumlu büyüme

Doğum hızı mevcut besin miktarına bağlı:

```
λ_eff(F) = λ·(1 − F/K)
```

Tüketim olmadığında ortalama davranış şu diferansiyel denklemle verilir:

```
dF/dt = λ(1 − F/K) = (λ/K)(K − F)
```

Çözmek için `u = K − F` değişken dönüşümü yapalım: `du/dt = −(λ/K)u`.
Buradan `u = u₀e^{−λt/K}`, yani:

```
F(t) = K − (K − F₀)·e^{−λt/K}          zaman sabiti K/λ = 120/2.5 = 48 s
```

`test_mean_field_ode_solution` testi, stokastik simülasyonun ortalamasının bu
diferansiyel denklemin çözümüne uyduğunu doğruluyor. Rastgele bir süreç ile
belirlenimci bir denklem arasındaki bu köprüye **ortalama alan
(mean-field)** yaklaşımı denir.

### 8.3 Neden lojistik değil?

Lojistik büyüme `dF/dt = rF(1 − F/K)` şeklindedir ve büyüme hızı F ile
orantılıdır. Yani besin sıfıra inerse bir daha asla geri gelmez (F = 0
yutucu durumdur). Lojistik model, kendi kendine çoğalan şeyleri (bakteri,
tavşan) anlatır. Bizim besinimiz ise topraktan kendiliğinden çıkan bir
kaynak gibi davranıyor, bu yüzden sabit kaynaklı (monomoleküler) model daha
uygun. Canlılar V0.3'te çoğalmaya başladığında **onların** dinamiği
lojistiğe benzeyecek.

### 8.4 Denge

Tüketim hızı C (besin/s) ise denge şu denklemden çıkar:

```
λ(1 − F*/K) = C    ⇒    F* = K(1 − C/λ)
```

Simülasyonda dengede `F* ≈ 13` gözleniyor. Buradan `C ≈ 2.5·(1 − 13/120)
≈ 2.23` besin/s çıkar. Doğrudan ölçülen tüketim (2.26/s) bununla uyumlu.

---

## 9. Rastgelelik ve determinizm

*Kod: `world.World.__init__`*

### 9.1 Sözde rastgele sayı üreteci (PRNG)

Bilgisayardaki "rastgele" sayılar aslında deterministik bir dizidir:
`s_{n+1} = f(s_n)`, `çıktı = g(s_n)`. Aynı seed her zaman aynı diziyi üretir.
NumPy'ın varsayılan üreteci **PCG64**: 128 bitlik bir doğrusal eşlik
üreteci (LCG) durumu ve bu durumun üzerine uygulanan bir çıktı permütasyonundan
oluşur. Periyodu 2¹²⁸ ve istatistiksel testlerden başarıyla geçiyor.

### 9.2 SeedSequence ile bağımsız akışlar

```python
init_seq, food_seq, brain_seq = SeedSequence(seed).spawn(3)
```

Tek bir tamsayıdan, hash tabanlı bir karıştırma (kriptografik değil) ile
birbirinden istatistiksel olarak bağımsız üç akış türetilir. Neden tek akış yerine üç?

Tek akış kullansaydık, beyin bir adımda fazladan bir rastgele sayı çektiğinde
ondan sonraki **tüm** besin konumları kayardı. Ayrı akışlarda beyni değiştirmek
çevreye dokunmaz. Bu, deney tasarımında **ortak rastgele sayılar (common
random numbers)** tekniği olarak bilinir. İki davranışı karşılaştırırken aynı
rastgeleliği kullanmak farkın varyansını düşürür:

```
Var(X − Y) = Var(X) + Var(Y) − 2·Cov(X, Y)
```

X ile Y pozitif ilişkili olursa (aynı çevrede ölçüldükleri için) Cov > 0 olur
ve fark daha az gürültüyle ölçülür.

Not: Besinler yenildikçe besin sayısı değişir, bu da sonraki doğum anlarını
değiştirir. Bu yüzden çevrenin tamamen aynı kalması ancak başlangıç durumu
için garantilidir. `test_brain_params_do_not_change_initial_environment`
tam olarak bunu sınıyor.

### 9.3 Determinizmin koşulları

1. Tüm rastgelelik NumPy Generator'larından gelir. Python'un `random` modülü,
   zaman damgası ya da `set` sırası kullanılmaz.
2. Δt sabittir ve hız yalnızca adım sayısını değiştirir.
3. Eşitlik durumları deterministik çözülür (`argmin` ilk indeksi döndürür).
4. Çarpışma çözücüsü sıradan bağımsızdır (Jacobi).
5. Görselleştirme durumu yalnızca **okur**, hiçbir zaman değiştirmez.

**Sınır:** Bit düzeyinde eşitlik aynı makine ve aynı NumPy sürümü için
geçerlidir. Farklı CPU'larda (SIMD komut setleri) veya farklı kütüphane
sürümlerinde `sin`/`exp` gibi fonksiyonların son bitleri farklı çıkabilir.

---

## 10. Hayatta kalma analizi: Kaplan–Meier

*Kod: `stats.kaplan_meier`*

T bir canlının yaşam süresi olsun. **Hayatta kalma fonksiyonu**
`S(t) = P(T > t)` olarak tanımlanır.

Hâlâ yaşayan canlılar için şunu biliyoruz: "en az şimdiki yaşı kadar yaşadı."
Ne zaman öleceğini ise bilmiyoruz. Bu tür eksik bilgiye **sağdan sansürlü**
veri denir. Sansürlü canlıları analizden atmak S(t)'yi olduğundan kötü
gösterir (yalnızca erken ölenleri saymış oluruz). Onları "ölmedi" diye saymak
da yanlıştır.

Kaplan–Meier çarpım-limit tahmincisi bu durumu doğru şekilde ele alır.
Sıralı ölüm zamanları t₁ < t₂ < … için:

```
S(t) = ∏_{t_i ≤ t} (1 − d_i/n_i)
```

- `d_i`: t_i anında ölen sayısı
- `n_i`: t_i anında hâlâ risk altında olan sayısı (yaşı ≥ t_i olanlar)

Mantığı koşullu olasılıkların çarpımıdır:
`P(T > t₂) = P(T > t₁)·P(T > t₂ | T > t₁)`.

**Adım adım örnek** (`test_kaplan_meier_textbook_example`):
süreler 1, 2, 2⁺, 3, 4⁺ (⁺ işareti sansürlü demek)

| t | n (risk altında) | d (ölen) | 1 − d/n | S(t) |
|---|---|---|---|---|
| 1 | 5 | 1 | 4/5 | 0.80 |
| 2 | 4 | 1 | 3/4 | 0.60 |
| 3 | 2 | 1 | 1/2 | 0.30 |

t = 2'de sansürlenen birey o anda hâlâ risk altında sayılır (n = 4), t = 3'te
ise artık sayılmaz (n = 2).

**Medyan hayatta kalma süresi:** S(t) ≤ 0.5 olan ilk t. Canlıların yarısından
azı öldüyse medyan tanımsızdır ve arayüzde "—" görünür.

**V0.1'e özel durum:** Bu sürümde herkes t = 0'da doğuyor ve ölüm anına kadar
kimse sansürlenmiyor. Bu yüzden S(t) = yaşayan(t)/N₀ olur ve popülasyon
grafiğiyle aynı şekli çizer. Bu bir hata değil. V0.3'te üreme eklendiğinde
doğum zamanları farklılaşacak ve KM eğrisi popülasyon eğrisinden ayrılacak.

---

## 11. Hesaplama karmaşıklığı

Tek bir adımın maliyeti (N canlı, M besin):

| İşlem | Karmaşıklık | N=30, M≈15–120 |
|---|---|---|
| Besin algılama | O(N·M) | ~3 000 çift |
| Komşu algılama | O(N²) | 900 çift |
| Çarpışma | O(N²·iter) | 1 800 |
| Beslenme | O(N·M) | ~3 000 |

Ölçülen süre adım başına ~0.33 ms, yani saniyede ~3 000 adım. Pygame'de 64×
hızda kare başına 32 adım ve çizimle birlikte ~12 ms, 60 FPS bütçesine (16.7 ms)
sığıyor.

---

## 12. Gözlenen kendiliğinden davranışlar ve açık sorular

Aşağıdakilerin hiçbiri koda açıkça yazılmadı. Hepsi kuralların etkileşiminden
kendiliğinden ortaya çıkıyor.

**Kendiliğinden ortaya çıkan taşıma kapasitesi.** Popülasyon her seed'de
30'dan başlayıp yaklaşık **14–18** canlıda dengeleniyor (900 s, 5 seed).

**Doygunluk israfı ve eşitsizlik.** Dengede (5 seed ortalaması, 600–900 s):

| Ölçüm | Değer |
|---|---|
| Ortalama canlı sayısı | 16.1 |
| Yenen besin | 2.26 besin/s → **56.4 enerji/s** |
| Gerçekte harcanan | **29.8 enerji/s** (kişi başı 1.85) |
| **Boşa giden** | **≈ %47** |

Hayatta kalanların enerjisi yüksek (~80/100). Dolu bir canlı temas ettiği
besini yine de yiyor ve fazlası `energy_max`'ta kırpılarak kayboluyor. Aç
canlılar ise o besine ulaşamadığı için ölüyor. İsraf olmasaydı aynı besin
akışı `56.4 / 1.85 ≈ 30` canlıyı besleyebilirdi.

**Araştırma soruları (V0.2+):**

1. "Yalnızca açken ye" kuralı taşıma kapasitesini 30'a yaklaştırır mı?
2. Seyir hızını §7.2'deki ekonomik hıza (v = 50, yani `cruise_accel = 75`)
   çekmek hayatta kalmayı artırır mı, yoksa daha hızlı tükenen besin bunu
   dengeler mi?
3. Bir sinir ağı beyni (V0.2) veya evrim (V0.3) bu stratejileri kendi başına
   keşfedebilir mi?
