# AETHER V0.4 — Matematiksel Temeller: Civilization

V0.1 ([MATEMATIK.md](MATEMATIK.md)), V0.2 ([MATEMATIK_V02.md](MATEMATIK_V02.md))
ve V0.3 ([MATEMATIK_V03.md](MATEMATIK_V03.md)) belgelerinin devamı. Her
bölümün başında ilgili kod yazıyor. Deney tasarımı ve karar kuralları
[V0.4_TEKNIK_KARAR.md](V0.4_TEKNIK_KARAR.md)'de (ön kayıt). Bu belge deney
sonucu içermez; modelin ve ölçümlerin matematiğini anlatır.

> **Görevler M1–M3** ([V0.4_GOREVLER.md](V0.4_GOREVLER.md)): §1, §3–§4 ve
> §9–§11'de formüller ve elle çözülmüş örnekler var, kod yok. Önce kâğıtta
> hesapla.

1. [RNN matematiği (Elman)](#1-rnn-matematiği-elman)
2. [Markov süreçleri, MDP ve POMDP](#2-markov-süreçleri-mdp-ve-pomdp)
3. [Shannon entropisi](#3-shannon-entropisi)
4. [Karşılıklı bilgi](#4-karşılıklı-bilgi)
5. [Mahkûm ikilemi](#5-mahkûm-ikilemi)
6. [Evrimsel oyun teorisi](#6-evrimsel-oyun-teorisi)
7. [Akraba seçilimi ve eşleşme](#7-akraba-seçilimi-ve-eşleşme)
8. [Hamilton kuralının varsayımları ve sınırları](#8-hamilton-kuralının-varsayımları-ve-sınırları)
9. [Tekrarlanan oyunlar ve karşılıklılık](#9-tekrarlanan-oyunlar-ve-karşılıklılık)
10. [Sosyal ağ analizi](#10-sosyal-ağ-analizi)
11. [Graf teorisi temelleri](#11-graf-teorisi-temelleri)
12. [Çoklu ajan sistemlerine giriş](#12-çoklu-ajan-sistemlerine-giriş)
13. [V0.4 modelinin matematiği](#13-v04-modelinin-matematiği)
14. [Varsayımlar ve sınırlar](#14-varsayımlar-ve-sınırlar)

[Kaynaklar](#kaynaklar)

---

## 1. RNN matematiği (Elman)

*Kod: `brain/social.py` — `SocialGenomeBrain.forward`, `SocialLayout.n_brain`, `set_slot`*

### 1.1 İleri beslemeliden tekrarlayana

V0.2'deki MLP bir **fonksiyondur**: aynı girdi her zaman aynı çıkışı verir.
Elman ağı (Elman 1990) gizli katmana bir önceki adımın gizli durumunu da ekler:

```
FF:    h   = tanh(W_x x + b)                       y   = W_o h + b_o
Elman: h_t = tanh(W_x x_t + W_h h_{t−1} + b)       y_t = W_o h_t + b_o
W_x ∈ ℝ^{H×D},  W_h ∈ ℝ^{H×H},  b ∈ ℝ^H,  W_o ∈ ℝ^{O×H},  b_o ∈ ℝ^O
```

AETHER'de D = 9, H = 8, O = 6. Koddaki adlar: W₁ = W_x, b₁ = b, W₂ = W_o,
b₂ = b_o. Çıkışlar V0.2'deki gibi dönüştürülür (itki σ, dönüş tanh, ye > 0);
yeni üç çıkış (iki sinyal, paylaş) `max(0, tanh(y))` ∈ [0, 1) olur.

Çıkış artık **geçmişe** de bağlıdır. h_t bir **durumdur**: geçmiş girdilerin
sabit boyutlu, sıkıştırılmış özeti. **W_h = 0 ise Elman ağı FF ağıdır.**
Kurucular bu yüzden küçük bir W_h ile başlar (elemanlar N(0, 0,05²)): sinyal
yokken yaklaşık V0.2 s2 gibi davranırlar, hafıza ancak evrimle büyüyebilir.

**Her canlının kendi ağırlıkları var.** N canlıyı birlikte işlerken canlı
indeksi n'yi açıkça yazalım:

```
h_{n,i} = tanh( Σ_j W_x[n,i,j]·x_{n,j} + Σ_k W_h[n,i,k]·h_{n,k} + b[n,i] )
y_{n,o} = Σ_i W_o[n,o,i]·h_{n,i} + b_o[n,o]
```

Toplamlar yalnızca j, k, i üzerindendir; n hiçbir toplamda dolaşmaz. Bir
canlının durumu başka bir canlının ağırlığıyla asla çarpılmaz.

### 1.2 Zamanda açma (unrolling)

u_t = W_x x_t + b yazıp tanımı içe doğru açalım:

```
h_1 = tanh(u_1 + W_h h_0)
h_2 = tanh(u_2 + W_h tanh(u_1 + W_h h_0))
h_3 = tanh(u_3 + W_h tanh(u_2 + W_h tanh(u_1 + W_h h_0)))
```

T adımlık bir RNN, **ağırlıklarını paylaşan** T katmanlı bir FF ağıdır. Katman
sayısı zamanla büyür, parametre sayısı büyümez.

**Sayılarla** (tek boyutlu, elle): w_x = 1, b = 0, h_0 = 0; girdi bir kez vurup
susuyor, x = (1, 0, 0, 0, …).

```
w_h = 0,5 :  h = 0,762  0,363  0,180  0,090  0,045  0,022    her adımda ≈ yarıya
w_h = 2   :  h = 0,762  0,909  0,949  0,956  0,957  0,958    h* = tanh(2h*) ≈ 0,958
```

İlkinde iz geometrik olarak söner (unutan hafıza). İkincide kalıcıdır: birim
bir **bit saklar** (iki kararlı nokta, ±0,958). FF ise ikinci adımda h = 0 verir.

### 1.3 Neden h hep (−1, 1)ⁿ içinde? Ne kadar hatırlar?

tanh: ℝ → (−1, 1); W_h ne kadar büyük olursa olsun |h_i| < 1. **Durum
patlayamaz.** Doğrusal bir RNN'de (h_t = W_h h_{t−1} + u_t) spektral yarıçap 1'i
aşınca h üstel büyür ve taşar. Çıkış da sınırlı:
`|y_o| ≤ Σ_i |W_o[o,i]| + |b_o[o]|`. (float64'te tanh(20) tam 1,0'dır; testler
bu yüzden `|h| ≤ 1` denetler.)

**Lipschitz.** tanh'ın türevi `1 − tanh² ≤ 1`, yani tanh 1-Lipschitz'tir:
`|tanh a − tanh b| ≤ |a − b|`. Aynı girdileri alan, farklı başlangıçlardan
(h, h′) çıkan iki kopya:

```
‖h_t − h′_t‖ ≤ ‖W_h (h_{t−1} − h′_{t−1})‖ ≤ ‖W_h‖₂ · ‖h_{t−1} − h′_{t−1}‖   ⇒   ‖h_t − h′_t‖ ≤ ‖W_h‖₂^t · ‖h_0 − h′_0‖
```

- **‖W_h‖₂ < 1 ⇒ büzülme.** Ağ başlangıcını üstel hızla unutur; hafıza süresi
  kabaca `τ ≈ −1/ln‖W_h‖₂` adım.
- **Yerel resim:** Jakobyen `J_t = diag(1 − h_t²)·W_h`; yerel büyümeyi J'nin
  spektral yarıçapı belirler. Her zaman `ρ(W_h) ≤ ‖W_h‖₂`.
- **Doygunluk hafızayı siler:** güçlü girdi |h| → 1 yapar, `1 − h² → 0`, J
  küçülür; durum yalnızca o anki girdiyi yansıtır.
- **ρ(W_h) > 1 ⇒ unutmaz ama patlamaz da:** sapmalar büyür, tanh sınırlar.
  Sonuç birden çok sabit nokta (§1.2'deki "bit"), döngü ya da sınırlı kaos.

**Sayılarla.** Kurucu W_h'si 8×8, elemanlar N(0, 0,05²). Dairesel yasa:
`ρ ≈ σ√H = 0,05·√8 ≈ 0,14`; 5 000 rastgele matriste ortalama 0,15 (%90 aralığı
0,11–0,20). İz her adımda ~0,15 katına iner: **kurucunun hafızası bir adımdan
kısadır** (Δt = 1/30 s). 1 s'lik (30 adım) bir izin ancak 1/e'ye düşmesi için
`ρ ≈ e^{−1/30} ≈ 0,967` gerekir. Nötr sürüklenme her nesilde bir W_h elemanının
varyansına `p·σ² = 2,5·10⁻⁴` ekler (MATEMATIK_V03 §2.1); σ_eff ≈ 0,34'e
(ρ ≈ 0,97) varmak ~460 nesil ister, koşular birkaç on nesil sürer. **Uzun hafıza
sürüklenmeyle gelmez; gelirse seçilimle gelir.**

### 1.4 Karşılaştırma: BPTT

Gradyanla eğitilen RNN'lerde zamanda geri yayılım (BPTT) k adım geriye bir
Jakobyen çarpımı verir: `∂h_t/∂h_{t−k} = J_t ⋯ J_{t−k+1}`, normu
~`(max‖J‖)^k`. ‖J‖ < 1 ise gradyan söner, > 1 ise patlar (Bengio vd. 1994);
LSTM/GRU bunun için icat edildi. **AETHER gradyanla eğitmez:** ağırlıklar yaşam
boyu sabit, yalnızca nesiller arasında mutasyonla değişir. Evrimsel karşılığı
ise var: bir ağırlık değişiminin 30 adım sonraki davranışa etkisi ~ρ³⁰ kadar
küçüktür; uyum yüzeyi "uzun hafıza" yönünde neredeyse düzdür. "Önce Elman
yeterli mi ölçülür" kararı (TEKNIK_KARAR §3) bunu sınıyor.

### 1.5 Parametre sayıları

Her katman (giriş + 1 bias) × çıkış parametre içerir (MATEMATIK_V02 §3.1):

```
FF   9-8-6  :  (9 + 1)·8  + (8 + 1)·6   =  80 + 54  = 134
RNN  9-8-6  :  134 + 8·8 (W_h)           = 134 + 64  = 198     (W_h'nin ayrı bias'ı yok)
FF12 9-12-6 :  (9 + 1)·12 + (12 + 1)·6  = 120 + 78  = 198
```

**Neden FF12?** RNN, FF'ten iyi çıkarsa açıklama hafıza da olabilir, daha çok
parametre de. FF12 aynı parametre sayısında hafızasız bir rakiptir (B2). Mutasyon
gen başına olduğundan aynı G aynı mutasyon yüküdür: `E[K] = G·p ≈ 19,8` gen,
`E|Δ|² = G·p·σ²` (MATEMATIK_V03 §1–§2). Parametre eşitliği kapasite eşitliği
değildir; yalnızca en bariz karıştırıcıyı kaldırır.

### 1.6 Hafıza ≠ kalıtım

| | Gizli durum h | Ağırlıklar (W_x, W_h, W_o, b, b_o) |
|---|---|---|
| Ne zaman değişir | Her adımda (yaşam içinde) | Yalnızca doğumda, mutasyonla |
| Yavruya geçer mi | ✗ (yeni doğanın h'si 0, `set_slot`) | ✓ (kopya + mutasyon) |
| Ne saklar | Bu yaşamın yakın geçmişi | Soyun evrimsel geçmişi |

Lamarkçı kalıtım yok. FF'teki `h` dizisi yalnızca son aktivasyondur, sonraki
adıma girmez. **Hafıza müdahaleleri (§13.5):** `memory_reset` her adımda h ← 0
yapar; evrimleşmiş RNN için h = 0 olağandışıdır, W_h h terimi kalkınca etkin
bias kayar ("hafıza yok" ile "dağılım dışı girdi" karışır). `memory_shuffle`
h'yi ağlı canlılar arasında karıştırır: dağılım korunur, bireyin **kendi**
geçmişiyle bağı kopar. Nedensel test budur (B1); aynı mantık §4.6'da.

## 2. Markov süreçleri, MDP ve POMDP

*Kod: `sensors.sense`, `brain/social.encode_social`, `civilization.MovingPatchFood`*

### 2.1 Markov özelliği ve MDP

Şu an bilindiğinde gelecek geçmişten bağımsızsa süreç **Markov**'dur:
`P(s_{t+1} | s_t, …, s_0) = P(s_{t+1} | s_t)`. AETHER dünyası bir bütün olarak
Markov'dur: bütün konumlar, hızlar, enerjiler, h'ler, besinler, iletişim tamponu
ve RNG durumları bilinince sonraki adım belirlenir. **Gecikmeli bir sistem,
gecikme tamponu duruma katılınca Markov olur** (sinyaller bir adım geç alınır,
§13.2). Fork (§13.5) buna dayanır: durumu kopyalamak geleceğin dağılımını
kopyalamaktır.

**MDP** = (S, A, P, R, γ): durumlar, eylemler, geçişler `P(s′|s, a)`, ödül,
indirim. Ajan s'yi **tam** görür; en iyi politika yalnızca şimdiki duruma
bağlıdır, `a = π(s)`. Tam gözlemde hafıza gereksizdir. AETHER'de açık bir ödül
yok; evrimin "ödülü" üremedir. MDP burada bir mercek, algoritma değil.

### 2.2 Kısmi gözlem: POMDP

POMDP'de ajan durumu değil bir gözlemi görür: (S, A, P, R, Ω, O),
`o_t ~ O(·|s_t)`. Bir AETHER canlısının gözlemi 9 sayı:

```
x₀ kendi enerjisi     x₁, x₂ en yakın besin (yakınlık, açı)    x₃, x₄ en yakın canlı
x₅ kendi hızı         x₆, x₇ alınan sinyal yoğunlukları        x₈ sesin yönü
```

Besin ve canlı yalnızca **120°'lik koni** içinde, 130 birim menzilde görülür.
Koninin dışı, diğerlerinin enerjileri ve genomları, yama merkezleri, saat
görülmez; diğerleri de kendi politikalarıyla hareket eder. **Sayılarla:** koni
alanı `(120/360)·π·130² ≈ 17 700` birim², dünya 700 000 birim²: canlı dünyanın
**%2,5'ini** görür. 100 besin düzgün dağılmışsa konide ortalama 2,5 besin vardır.

**Algısal karışma (aliasing).** "Besin yok" gözlemi iki durumda aynıdır: besin
az önce koninin kenarından çıktı, ya da 200 birim boyunca hiç besin yok. En iyi
eylemler farklı (dön / düz git), gözlem aynı. x₈ = 0 da iki anlamlı: ses yok ya
da ses tam önden.

### 2.3 İnanç durumu

POMDP'de yeterli istatistik **inanç durumudur**:

```
b_t(s)      = P(s_t = s | o_1, …, o_t, a_1, …, a_{t−1})
b_{t+1}(s′) = (1/Z) · O(o_{t+1}|s′) · Σ_s P(s′|s, a_t) · b_t(s)       (Bayes; Z normalleştirir)
```

POMDP, inanç uzayında bir MDP'dir (Kaelbling, Littman & Cassandra 1998).
`b_{t+1} = τ(b_t, a_t, o_{t+1})` ile `h_t = f(h_{t−1}, x_t)` aynı kalıptadır:
**RNN, sabit boyutlu, evrimle şekillenmiş bir yaklaşık inanç süzgecidir.** Önceki
eylem ayrıca verilmez ama h_{t−1} ve x_{t−1}'in deterministik fonksiyonudur.

### 2.4 Tepkisel politika ve hareketli yamalar

FF politikası **tepkiseldir**: `a_t = π(o_t)`. POMDP'de en iyi hafızasız
politika, en iyi politikadan keyfi ölçüde kötü olabilir ve bazen rastgele olması
gerekir (Singh, Jaakkola & Jordan 1994); AETHER politikaları deterministik. FF'in
hafızası yine de tam sıfır değil: enerji son yemekten beri geçen süreyle azalır,
hız ve yön geçmiş kararların izidir. Doğrusu: FF'in **iç (nöral)** hafızası yok.

**Geçmişin önemli olduğu örnek (Deney B).** 4 Gauss besin yaması (σ = 80), arka
plan payı 0,2. Merkezler çember çizer:

```
c_k(t) = c_k⁰ + 150 · (cos, sin)(2πt/600 + φ_k)       merkez hızı = 2π·150/600 ≈ 1,57 birim/s
```

Seyir hızı ~33 birim/s; yama onlarca saniye neredeyse yerinde durur: **"Az önce
besin bulduğum yer, yakında yine besin bulacağım yerdir."** Faydalı geçmiş
değişkeni "son yemekten beri geçen süre"dir. Klasik strateji **alan kısıtlı
arama**: yedikten sonra keskin dön, bölgede kal; uzun süre bulamazsan düz git.
FF, "az önce yedim, E = 60" ile "uzun süredir arıyorum, E = 60"yı ayıramaz. RNN
ayırabilir, ama h'nin saniyeler süren bir sızdıran toplayıcı olması gerekir
(§1.3: ρ ≈ 1). Test: B-RNN, B-FF, B-FF12 ve `memory_shuffle` (TEKNIK_KARAR §5).

## 3. Shannon entropisi

*Kod: `social_graph.entropy_bits`*

```
H(X) = −Σ_x p(x) · log₂ p(x)          (bit; 0·log 0 = 0)
```

V0.3 §6'da nat kullanmıştık: `1 nat = 1/ln 2 ≈ 1,443 bit`. **Yorum:** X'in
değerini öğrenmek için ortalama kaç evet/hayır sorusu gerekir (en iyi kodlamada).

- **H ≥ 0**, çünkü 0 < p ≤ 1 iken −log p ≥ 0. **H = 0 ⇔ X deterministik.**
- **H ≤ log₂ K** (K değer sayısı), eşitlik yalnızca düzgün dağılımda.
- **İkili entropi** `h(p) = −p log₂ p − (1−p) log₂(1−p)`: h(0,5) = 1,
  h(0,4) ≈ 0,971, h(0,1) ≈ 0,469.

Üst sınırın kanıtı (Jensen, log içbükey):

```
H = Σ p(x)·log(1/p(x)) ≤ log Σ p(x)·(1/p(x)) = log K       eşitlik ⇔ 1/p(x) sabit ⇔ düzgün
```

**Sayılarla.** AETHER sinyali iki kanal × 4 düzey = 16 duruma nicemlenir
(§4.5): en büyük entropi **4 bit**. Popülasyon hep susuyorsa H = 0; I ≤ H
olduğundan (§4.2) susan popülasyonun sinyali **hiçbir şey** hakkında bilgi
taşıyamaz. `frac_silent_late` bu durumun payıdır.

**Ortak ve koşullu entropi, zincir kuralı.**

```
H(X, Y)  = −Σ p(x,y) log₂ p(x,y)
H(Y | X) = Σ_x p(x)·H(Y | X = x) = −Σ p(x,y) log₂ p(y|x)      (X bilinince kalan ortalama belirsizlik)
p(x,y) = p(x)·p(y|x)  ⇒  −log p(x,y) = −log p(x) − log p(y|x)  ⇒  H(X, Y) = H(X) + H(Y|X)
```

Genelleşir: `H(X₁, …, X_n) = Σ_i H(X_i | X₁, …, X_{i−1})`. Bağımsızlıkta
H(X, Y) = H(X) + H(Y). **Koşullamak ortalamada belirsizliği azaltır:**
`H(Y|X) ≤ H(Y)` (§4.2). Tek bir x için H(Y | X = x) > H(Y) olabilir.

## 4. Karşılıklı bilgi

*Kod: `social_graph.mutual_information`, `signal_information`, `quantize_signal`, `SocialRecorder.sample`*

### 4.1 Tanım ve türetme

```
I(X; Y) = H(X) − H(X|Y) = H(Y) − H(Y|X) = H(X) + H(Y) − H(X, Y)
        = Σ_{x,y} p(x,y) · log₂ [ p(x,y) / (p(x)·p(y)) ]

H(X) − H(X|Y) = −Σ p(x,y) log p(x) + Σ p(x,y) log p(x|y)
              = Σ p(x,y) log [p(x|y)/p(x)] = Σ p(x,y) log [p(x,y)/(p(x)p(y))]
```

Üçüncü biçim zincir kuralından: H(X|Y) = H(X, Y) − H(Y). **Yorum:** Y'yi
öğrenince X hakkındaki belirsizlik ortalama kaç bit azalır?

### 4.2 Özellikler

- **Simetri:** formül x ile y'yi değiştirince aynı kalır.
- **Negatif olmama:** `I = D_KL(p_XY ‖ p_X·p_Y) ≥ 0`; Gibbs (Jensen):
  `−D_KL(p‖q) = Σ p log(q/p) ≤ log Σ q = 0`.
- **I = 0 ⇔ bağımsızlık.** Korelasyondan güçlü: doğrusal olmayan bağı da yakalar.
- **I ≤ min(H(X), H(Y)).** Değerleri birebir yeniden adlandırmak I'yı
  değiştirmez: sinyalin "anlamı" uzlaşımsaldır, I yalnızca ilişkiyi ölçer.
- **Veri işleme eşitsizliği:** X → Y → Z Markov zinciriyse `I(X; Z) ≤ I(X; Y)`.
  Alıcının girdisi, sinyalin zayıflamış, başka seslerle toplanmış, tanh ile
  ezilmiş, gürültülenmiş halidir: alıcıya ulaşan bilgi sinyaldekini aşamaz.

### 4.3 Elle bir örnek

100 örnek: sinyal (açık/kapalı) ile göndericinin besin görmesi (F).

| | besin gördü | görmedi | toplam |
|---|---|---|---|
| sinyal açık | 30 | 10 | 40 |
| sinyal kapalı | 10 | 50 | 60 |
| toplam | 40 | 60 | 100 |

```
Yol 1:  H(S) = h(0,4) = 0,971      H(S|F=1) = h(30/40) = 0,811      H(S|F=0) = h(10/60) = 0,650
        H(S|F) = 0,4·0,811 + 0,6·0,650 = 0,715        I = 0,971 − 0,715 = 0,256 bit
Yol 2:  0,3·log₂(0,3/0,16) + 2·0,1·log₂(0,1/0,24) + 0,5·log₂(0,5/0,36) = 0,272 − 0,253 + 0,237 = 0,256 bit
Yol 3:  H(S, F) = −(0,3 log 0,3 + 2·0,1 log 0,1 + 0,5 log 0,5) = 1,685    I = 0,971 + 0,971 − 1,685 = 0,256 bit
```

Tek tek terimler negatif olabilir, toplam olamaz. Üç yol aynı sonucu vermiyorsa
bir hata var.

### 4.4 Sayımdan tahmin: yanlılık, Miller–Madow, G-testi

`p̂(x,y) = n_xy/N` alıp formüle koymak **plug-in** tahmindir. X ve Y bağımsız
olsa bile örneklem dalgalanmaları tabloda sahte bir ilişki yaratır. Plug-in I,
örneklem dağılımının karşılıklı bilgisidir, hep ≥ 0'dır: gerçek değer 0 iken
tahmin ancak yukarı sapabilir. **Pozitif yanlılık.** Miller (1955):
`E[Ĥ] ≈ H − (K − 1)/(2N)` nat (K dolu hücre sayısı). Üç entropiye uygulayalım:

```
E[Î] − I ≈ −(K_x − 1)/(2N) − (K_y − 1)/(2N) + (K_xy − 1)/(2N) = (K_xy − K_x − K_y + 1)/(2N)   nat
                                                              = (K_xy − K_x − K_y + 1)/(2N ln 2) bit
```

K_x, K_y dolu satır ve sütun, K_xy dolu hücre sayısı. **Miller–Madow
düzeltmesi** bu terimi çıkarır; kod sonuç negatifse 0 yapar. Bütün hücreler
doluysa terim `(K_x − 1)(K_y − 1)/(2N ln 2)` olur.

**G-testiyle aynı sayı.** Olabilirlik oranı
`G = 2 Σ n_xy ln[n_xy N/(n_x n_y)] = 2N·Î_nat`, bağımsızlık altında asimptotik
χ², serbestlik derecesi `(K_x − 1)(K_y − 1)`. χ²_k'nin ortalaması k olduğundan
`E[Î_nat] ≈ (K_x − 1)(K_y − 1)/(2N)`: başka yoldan aynı terim. Kodda
`G = 2N·I_bit·ln 2`, p-değeri χ² kuyruğundan.

**Sayılarla.** §4.3: düzeltme `1/(200·ln 2) = 0,0072` bit ⇒ I_MM ≈ 0,249;
`G = 200·0,256·ln 2 ≈ 35,5`, sd = 1, p ≈ 2,5·10⁻⁹. AETHER'in I(sinyal; besin)
tablosu 16 × 2: N = 1 000 bağımsız örnekte beklenen sahte bilgi
`15/(2 000·ln 2) ≈ 0,0108` bit; hızlı bir benzetimde (2 000 tekrar) plug-in
ortalaması 0,0110 bit çıktı.

**Uyarı: örnekler bağımsız değil.** Her yaşayan ağlı canlıdan saniyede bir örnek
alınır; aynı canlının ardışık örnekleri ilişkilidir (görüşteki besin saniyelerce
kalır, sinyal yavaş değişir). Etkin örneklem N'den çok küçük: p-değerleri fazla
iyimser, yanlılık düzeltilenden büyük. Karar kuralları bu yüzden p'ye değil,
**koşu başına** değerlerin eşleştirilmiş farklarına dayanır.

### 4.5 AETHER'de nicemleme

```
q(s) = 0 sessiz (s < 0,05)   1 düşük (< 1/3)   2 orta (< 2/3)   3 yüksek (≥ 2/3)
sinyal durumu S = (q(s₁), q(s₂))   →   4 × 4 = 16 durum
```

Her saniye her yaşayan ağlı (ve signaler) canlı için üçlü kaydedilir: (S,
göndericinin besin görmesi ∈ {0, 1}, enerji kutusu E/E_max < 0,4 / 0,4–0,75 /
≥ 0,75). Ölçümler **I(S; besin)** (16 × 2) ve **I(S; enerji)** (16 × 3), ilk ve
son üçte birlik pencerelerde. Nicemleme bilgi kaybettirir: veri işleme
eşitsizliğine göre `I(q(s); Y) ≤ I(s; Y)`, yani ölçülen değer bir **alt sınır**.

### 4.6 Bilgi ≠ fayda: nedensellik

Bu bölümün en önemli fikri. I(sinyal; gönderici durumu) > 0, sinyalin gönderici
hakkında bilgi **içerdiğini** söyler. Fayda için bütün halkalar gerekir:

```
gönderici durumu ─(1)→ sinyal ─(2)→ alıcının girdisi ─(3)→ alıcının davranışı ─(4)→ alıcının uyumu
```

MI yalnızca (1)'i ölçer ve (1) **bedavadır**. Sinyal `max(0, tanh(y₃))`; y₃
gizli katman üzerinden besin girdilerine bağlı ve kurucularda sinyal çıkış
ağırlıkları rastgele (N(0, 0,3²)). Sinyal tabanda takılı kalmadıkça I > 0
kendiliğinden vardır (TEKNIK_KARAR §1, A2). NONE'da kanal yoktur ama ağ yine
sinyal hesaplar: nötr taban çizgisi (A2′).

Nedensel soru başkadır: **alıcı bu bilgiyi kullanıp daha iyi besleniyor mu?**
Bu bir müdahale sorusudur.

**Kanalı kesmek** (`comm_off`): x₆, x₇, x₈ tam 0 olur (gürültü de eklenmez) ve
sinyal bedeli kalkar. Evrimleşmiş alıcı tam 0 girdi hiç görmemiştir (kanal
açıkken σ = 0,05 gürültü hep var). Sıfırlanan girdi her gizli birimin ön
aktivasyonunu `Δz = −W_x[:, 6:9]·x_{6:9}` kadar kaydırır: bir **bias kayması**,
sinyal hiç bilgi taşımasa bile davranışı değiştirir. Ölçülen etki = bilgi +
dağılım dışı girdi + kalkan bedel. Karışır.

**Karıştırmak** (`scrambled`): her adımda sinyal değerleri yaşayan göndericiler
arasında rastgele permütasyonla dağıtılır. Korunan: her adımdaki değer kümesi
(marjinal dağılım), göndericinin bedeli (kendi yaydığını öder), gönderici sayısı
ve konumları, alıcı gürültüsü. Yok edilen: bir değer ile **o** göndericinin
durumu ve konumu arasındaki bağ. Girdi dağılımı yaklaşık aynı kalır ama gönderici
hakkında bilgi taşımaz. Bozulmamış ile karıştırılmış kolun farkı **bilginin
nedensel değeridir**: bir plasebo kontrolü.

```
kesme:       E[Y | do(X = 0)]                         − E[Y]
karıştırma:  E[Y | do(X ~ P(X), durumdan bağımsız)]   − E[Y]          (Y: beslenme, X: alınan girdi)
```

İkincisi dağılımı korur, yalnızca bağımlılığı değiştirir. Tam değil, yaklaşık:
yüksek sesli göndericilerin mekânsal kümelenmesi de değişir (zaten bilginin
kendisi budur). Ön kayıt bu yüzden bilgi testini karıştırma koluna bağladı (A2;
hafıza için `memory_shuffle`, B1; TEKNIK_KARAR §6). Pozitif kontrol SIGNALER
(anlamı elle kodlanmış besin çağrısı), kanalın faydalı bilgi **taşıyabildiğini**
sınar (A-K).

## 5. Mahkûm ikilemi

*Kod: `sharing.transfer` (paylaşımın enerji hesabı)*

### 5.1 Getiri matrisi, Nash, bağış oyunu

İki oyuncu, iki eylem: iş birliği (C), ihanet (D). Satır oyuncusunun getirisi:

| | rakip C | rakip D |
|---|---|---|
| **ben C** | R (ödül) | S (enayi) |
| **ben D** | T (ayartı) | P (ceza) |

Koşullar: **T > R > P > S** ve **2R > T + S** (ikincisi, tekrarlanan oyunda
sırayla sömürmenin karşılıklı iş birliğinden kötü olmasını sağlar, §9). Rakip C
ise T > R ⇒ D; rakip D ise P > S ⇒ yine D. D **kesin baskındır**, (D, D) tek Nash
dengesidir. Oysa R > P: ikisi de C oynasa ikisi de kazanırdı. Bireysel akılcılık
ile toplu çıkar çatışır.

**Bağış oyunu:** C, c bedel öder ve rakibe b kazandırır.

```
R = b − c,  S = −c,  T = b,  P = 0       T > R > P > S ⇔ b > b − c > 0 > −c ⇔ b > c > 0       2R > T + S ⇔ b > c
```

C ile D'nin farkı, rakip ne yaparsa yapsın **hep −c**: baskınlığın en açık hali.

### 5.2 AETHER'de paylaşım: ham enerjide ikilem bile değil

Bağışçı x gönderir, alıcıya η·x ulaşır (η = 0,9): `c = x`, `b = 0,9·x` ⇒
`R = b − c = −0,1·x < 0 = P`. Karşılıklı paylaşım iki tarafa da %10 kaybettirir;
(D, D) hem bireysel hem toplu olarak en iyisi. İkilem değil, düz israf. ETA-50'de
(η = 0,5) R = −0,5·x.

### 5.3 Enerjinin marjinal değeri

Ama uyum enerji değildir. V(E), E enerjili bireyin beklenen gelecekteki yavru
sayısı (üreme değeri) olsun:

```
c_uyum = V(E_b) − V(E_b − x)    ≈ V′(E_b)·x          (b: bağışçı)
b_uyum = V(E_a + ηx) − V(E_a)   ≈ η·V′(E_a)·x        (a: alıcı)
b_uyum / c_uyum ≈ η·V′(E_a)/V′(E_b)         verimli ⇔ V′(E_a)/V′(E_b) > 1/η ≈ 1,11
```

| Enerji bölgesi | V′ | Neden |
|---|---|---|
| E → 0 | Çok büyük | Açlık ölümü; her birim besin aramaya zaman kazandırır |
| Orta | Orta | |
| 90'ın hemen altı | Büyük (olgun, beklemesi bitmiş bireyde) | Üreme eşiği: bir birim üremeyi şimdi ile sonra arasında belirleyebilir |
| 100'e yakın | Küçük | Tavan: fazlası yenince israf olur (MATEMATIK_V02 §1–2) |

**Sayılarla (kaba).** Alıcı E = 3'te. Bazal 1 E/s + hareket
`c₁v² ≈ 4·10⁻⁴·33² ≈ 0,44` E/s ⇒ ~2 s sonra ölüm. E = 80'deki bağışçı ~1 s tam
paylaşımla ~10 E gönderir, alıcıya ~9 E ulaşır: ~6 s ek süre. Konide ortalama
2,5 besin varken (§2.2) bu çoğu zaman yeter: b_uyum büyük. Bağışçı 80'den 70'e
iner, üreme eşiğine ~0,4 besin geç varır: c_uyum küçük. Tersine, 89'daki bir
bağışçının 60'taki alıcıya vermesi oranı 1'in çok altına iter.

**Ama bağışçı alıcının enerjisini göremez.** Kararı yalnızca kendi V′(E_b)'sine
ve ortalama bir alıcıya göre koşullayabilir. Alıcının ihtiyacını ancak bir sinyal
taşıyabilir; I(sinyal; enerji) bu yüzden ölçülüyor. b_uyum > c_uyum olsa bile
oyun uyum biriminde bir mahkûm ikilemidir: bireye D yine baskın. İş birliği için
eşleşme (§7) ya da karşılıklılık (§9) gerekir. Bkz. görev B3.

## 6. Evrimsel oyun teorisi

*Kod: `civ_batch.invasion_task` (Deney E)*

### 6.1 ESS ve replikatör dinamiği

ESS tanımı MATEMATIK_V03 §8.2'de (Maynard Smith & Price 1973): her T ≠ S için
`E(S,S) > E(T,S)`, ya da eşitlikte `E(S,T) > E(T,T)`. Kesin Nash ⇒ ESS ⇒ Nash.
Bağış oyununda `E(D,D) = 0 > E(C,D) = −c`: **D bir ESS'dir**;
`E(D,C) = b > E(C,C) = b − c`: **C değildir**. x, C'lerin sıklığı, eşler
rastgele:

```
f_C = x·b − c,     f_D = x·b,     f̄ = x·f_C + (1 − x)·f_D
ẋ = x·(f_C − f̄) = x(1 − x)·(f_C − f_D) = −c·x(1 − x)       (f_C − f̄ = (1 − x)(f_C − f_D))
```

Sabit noktalar 0 ve 1; g(x) = −c·x(1 − x) için g′(0) = −c < 0 (kararlı),
g′(1) = c > 0 (kararsız). Çözüm lojistik düşüş:
`x(t) = x₀e^{−ct}/(1 − x₀ + x₀e^{−ct})`. **Price bağlantısı:** z "C mi?"
göstergesiyse Var(z) = x(1−x) ve `ẋ = Var(z)·(f_C − f_D)`: seçilim tepkisi =
varyans × uyum farkı (MATEMATIK_V03 §3'ün sürekli zaman hali).

### 6.2 İstila analizi

Nadir bir mutant (ε → 0) yerleşiklerden uyumluysa yayılır:
`ε̇ ≈ ε·(f_mutant − f_yerleşik)`. AETHER'de bedavacı (`KIND_CHEATER`) aynı ağı
taşır, ama paylaş çıkışı hep 0 ve bu kalıtsal. Alıcıyı konum seçtiği için
bedavacı, yanındaki herkes kadar yardım alır, bedel ödemez:

```
f_bedavacı − f_yerleşik ≈ c̄ − (bedavacının akraba komşuları da bedavacı olduğu için kaybettiği yardım)
```

İkinci terim eşleşme terimidir (§7); sıfırsa bedavacı hep istila eder. Bedavacı
sinyal vermeye ve bedelini ödemeye devam eder, yalnızca paylaşmaz.

### 6.3 Neden nötr işaretli kontrol? Sürüklenme

Deney E: FULL'un 7 200 s'deki dünyasından aynı 5 rastgele neural birey seçilir;
bir kolda bedavacıya çevrilir, ötekinde yalnızca **işaretlenir**. İki kol aynı
kopyadan başlar, 1 800 s izlenir. Ölçüt: yaşayanlar içinde bu 5 bireyin
soyundan gelenlerin payı. E1 = (bedavacı kolunda pay) − (işaretli kolda pay).

**Nötr bir tip de şans eseri yayılır ya da kaybolur.** Sıklığı p bir
martingaldir, `E[p_t] = p₀`, ama varyansı büyür (Wright–Fisher, t nesil):
`Var(p_t) ≈ p₀(1 − p₀)·t/N_e`. **Sayılarla (örnek değerler):** N_e = 40,
p₀ = 5/40 = 0,125, t = 10 ⇒ Var ≈ 0,027, ss ≈ 0,17, yani ss > p₀! Tek koşuda payın
0,125'ten 0,30'a çıkması hiçbir şey kanıtlamaz. Seçilen 5 bireyin yaşlı ya da aç
olması gibi seçilimle ilgisiz nedenler de var. İşaretli kol bunların hepsini
**aynen** içerir (aynı bireyler, aynı RNG durumu); eşleştirilmiş fark onları
götürür. 30 seed kalan ayrışma gürültüsünü ortalar.

**Kaba kural:** seçilim sürüklenmeye ancak `|N_e·s| ≫ 1` iken baskın gelir;
N_e ≈ 40 ise nesil başına s ≲ 0,025'lik avantajı tek koşuda görmek zor.
Paylaşım 7 200 s'de zaten aşınmışsa E farklı yorumlanır (TEKNIK_KARAR §5).

## 7. Akraba seçilimi ve eşleşme

*Kod: `sharing.nearest_partner`, `EvoWorld._place_offspring`, `CivWorld._place_offspring`, `civ_batch._close_kin_fn`*

### 7.1 Hamilton kuralı, Price denkleminden

z_i bireyin paylaşma genotipi (ör. SPI, §13.4), z′_i yardım ettiği bireyinki.
Doğrusal uyum modeli ve Price seçilim terimi (MATEMATIK_V03 §3):

```
w_i = w₀ − c·z_i + b·z′_i
Cov(w, z) = −c·Var(z) + b·Cov(z′, z) > 0   ⇔   b·Cov(z′, z)/Var(z) > c   ⇔   r·b > c
```

**r = Cov(z′, z)/Var(z)**: eşin genotipinin kendi genotipine regresyon katsayısı
(Hamilton 1970; Queller 1992). "Ortak gen oranı" değil, popülasyona **göreli** bir
istatistik: rastgele eşlerde 0, negatif de olabilir.

**Eşeysiz popülasyonda akrabalık.** Hamilton'ın (1964) soy değerleri (klon 1,
öz kardeş 0,5) eşeyli diploidler içindir. AETHER'de aynı kurucudan gelen herkes
soy bakımından "akraba"dır; bir kurucu soyu sabitlenirse "aynı soy" ölçüsü bilgi
taşımaz. Önemli olan, eşin ortalama bir bireyden ne kadar benzer olduğudur. Ön
kayıt bu yüzden yakın akrabalığı (en yakın ortak ata ≤ 2 nesil: ebeveyn–yavru,
kardeş, büyükebeveyn, yeğen, kuzen) ve genom mesafesini ekledi (TEKNIK_KARAR §6).

### 7.2 Eşleşme: akrabalık yalnızca bir yol

Queller (1985), Fletcher & Doebeli (2009): gereken, iş birlikçilerin eşlerinin
ihanetçilerinkinden daha iş birlikçi olmasıdır; nedeni önemli değil.

```
f_C = b·P(eş C | ben C) − c,     f_D = b·P(eş C | ben D)
f_C − f_D = b·[P(eş C | ben C) − P(eş C | ben D)] − c = a·b − c
```

a, **eşleşme (assortment) katsayısı**; rastgele eşleşmede 0, ikili modelde
regresyon r'sine eşit. Akrabalıktan, mekândan, eş seçiminden ya da tanıma
işaretlerinden ("yeşil sakal") gelebilir. §6.1'in replikatörüne eklersek
`f_C = (a + (1 − a)x)·b − c`, `f_D = (1 − a)x·b` ⇒ `f_C − f_D = a·b − c`: Hamilton
kuralı replikatör dinamiğinden yeniden çıkar.

### 7.3 AETHER: alıcıyı konum seçer, viskozite eşleşme yaratır

`nearest_partner`: menzil (21 birim = 3r, r = 7) içindeki **en yakın** başka
yaşayan canlı; eşitlikte küçük indeks. Ağ alıcıyı seçemez; akrabalığını,
enerjisini, geçmişini göremez. a tamamen mekânsal genetik yapıdan gelir:
`a = P(en yakın paylaşan | ben paylaşan) − P(en yakın paylaşan | ben paylaşmayan)`.

**Doğum yeri.** "near" (varsayılan): yavru ebeveynden 2r = 14 birim uzağa,
rastgele yöne konur. Bu temas mesafesidir ve 21'lik menzilin içindedir: yeni
doğan, doğduğu an ebeveynin aday alıcısıdır. "random" (Deney D, RANDOM-BIRTH):
dünyada düzgün rastgele bir yer; yerel benzerlik ortalamaya iner, a ≈ 0.

**Viskozite.** Dağılım sınırlıysa akrabalar bir arada kalır, komşular rastgele
çiftlerden benzer olur: a > 0. AETHER'de dağılım yalnızca doğumla olmaz: canlılar
~33 birim/s hareket eder, 21 birimlik menzile göre karışma hızlıdır. Doğumdaki
yakınlık büyük olasılıkla saniyeler mertebesinde dağılır ("akrabalık hızla
seyreliyor", TEKNIK_KARAR §1). Ölçümler: yardımın yakın akrabaya giden payı ve boş
modeldeki karşılığı (D2, §9.4), genom mesafesi.

### 7.4 Akraba rekabeti eşleşmeyi silebilir: Taylor (1992)

Viskozite iki şeyi birden artırır: akrabaya **yardım fırsatını** ve akrabalar
arası **rekabeti**. Komşu akrabana yardım etmek, aynı yerel kaynak için diğer
akrabalarınla yarışan birine yardım etmektir. Taylor (1992) şu varsayımlarla bir
model kurdu: her bölgede yoğunluk sabit (her yer hep dolu), nesiller örtüşmüyor,
yavrular boşalan yerler için **yerel** yarışıyor. Bu varsayımlar altında
viskozitenin getirdiği akrabalık artışı, akraba rekabetindeki artışla **tam
olarak** sıfırlanır: viskozite tek başına özgeciliği kayırmaz. Wilson, Pollock &
Dugatkin (1992) benzetimle aynı sonuca vardı. İptal evrensel değil: örtüşen
nesiller (Taylor & Irwin 2000), boş yerler, esnek nüfus ya da yardımdan geniş
ölçekli rekabet özgeciliğe alan açabilir.

| Taylor (1992) | AETHER |
|---|---|
| Yerel yoğunluk sabit | Canlılar hareket eder, nüfus dalgalanır |
| Nesiller örtüşmez | Örtüşür (sürekli doğum, yaşlanma) |
| Rekabet yerel | Besin rekabeti yerel (akrabalar aynı besin için yarışır); slot rekabeti **küresel** |

Teoriden "viskozite paylaşımı destekler" ya da "desteklemez" çıkarılamaz; Deney D
bu yüzden ampirik (D1).

## 8. Hamilton kuralının varsayımları ve sınırları

*Kod: `sharing.transfer`, `civ_batch.civ_summary` (`price_spi`)*

1. **Toplanabilirlik:** w, z ve z′'de doğrusal, sinerji yok. Karşılıklı yardımın
   getirisi tek tek yardımların toplamından farklıysa kurala ek bir terim girer
   (Queller 1985).
2. **Zayıf seçilim:** r, b, c seçilimin işlediği popülasyonda ölçülür; seçilim
   güçlüyse popülasyonla birlikte değişirler.
3. **Sabit b ve c.** AETHER'de ikisi de durumla değişir: bağışçı istediğinden
   azını verebilir (`gönder = min(istenen, E_b, …)`); alıcı tavandaysa
   `(E_max − E_a)/η = 0`, hiçbir şey aktarılmaz; 21 birim içinde komşu yoksa
   paylaşım yok; b alıcının V′'sine bağlı (§5.3).
4. **r doğru ölçülüyor:** gerçek alıcı o anki en yakın komşudur, akrabalığı
   doğumdan beri geçen süreyle değişir; r popülasyona görelidir (§7.1).
5. **Akraba rekabeti yok** (ya da b'ye katılmış): §7.4.
6. **Kapsayıcı uyum muhasebesi eksiksiz:** eylemin herkese etkisi (rakiplere,
   besin tüketimi üzerinden dolaylı etkiler dahil) r ile ağırlıklanmalı.

**Regresyon tanımı ve totoloji.** b ve c kısmi regresyon katsayıları olarak
tanımlanırsa kural Price denkleminden **her zaman** çıkar (Queller 1992). Ama o
zaman b ve c sabit parametre değil, popülasyona ve duruma bağlı istatistiktir:
kural doğru kalır, öngörü gücünü yitirir. Tartışma sürüyor (Nowak, Tarnita &
Wilson 2010 ve yanıtları).

**AETHER için: kural bir teorem değil, büyüklük mertebesi rehberidir.** Ham
enerjide `b/c = η = 0,9`, yani `r·0,9 > 1` gerekir; r ≤ 1 iken imkânsız
(c/b ≈ 1,11, TEKNIK_KARAR §1). Paylaşım ancak durum bağımlı değer farkıyla
(V′(E_a) ≫ V′(E_b)) seçilebilir; H0-koop öngörüsünün mantığı budur. Seçilimin
yönü doğrudan da ölçülüyor: `price_spi = Cov(yavru sayısı, SPI)/ortalama yavru
sayısı`, bütün neural bireyler üzerinden.

## 9. Tekrarlanan oyunlar ve karşılıklılık

*Kod: `social_graph.reciprocity_weighted`, `reciprocity_binary`, `flow_decomposition`, `proximity_null`*

### 9.1 Geleceğin gölgesi

Her turdan sonra w olasılıkla bir tur daha oynanır (beklenen tur sayısı
1/(1 − w)). **ALLD** hep D oynar; **TFT** (kısasa kısas) önce C, sonra rakibin son
hamlesini kopyalar.

```
TFT – TFT  :  R + wR + w²R + …  = R/(1 − w)
ALLD – TFT :  T + wP + w²P + …  = T + wP/(1 − w)
TFT'ye ALLD giremez  ⇔  R/(1 − w) ≥ T + wP/(1 − w)  ⇔  R ≥ T(1 − w) + wP  ⇔  w ≥ (T − R)/(T − P)
```

Sırayla sömürmeye karşı ek koşul `w ≥ (T − R)/(R − S)` (Axelrod & Hamilton 1981).
Bağış oyununda ikisi de `c/b`'dir: **w > c/b**, Hamilton kuralının ikizi (r'nin
yerinde w; Nowak 2006). **Sayılarla:** b/c = 2 ⇒ w > 0,5, aynı eşle ortalama
2'den fazla karşılaşma. AETHER'de ham enerjide c/b ≈ 1,11 > 1: hiçbir w < 1
yetmez. Axelrod'un turnuvalarında TFT kazandı: iyi, misillemeci, affedici,
anlaşılır. Kesin ESS değildir: ALLC nötr olarak sızabilir, gürültüde iki TFT
birbirine ihanet yankısı yapar.

### 9.2 AETHER'de doğrudan karşılıklılık neden kurulamaz

| Gerekli | AETHER |
|---|---|
| Aynı eşle tekrar karşılaşma | Kısmen (komşular bir süre yakın kalır) |
| Eşi tanıma | ✗ kimlik girdisi yok; yalnızca en yakın canlının yakınlığı ve açısı |
| Eşin ne yaptığını hatırlama | FF: hafıza yok. RNN: var, ama "kimden enerji aldım" girdisi yok; kendi enerjisi besinle de değişir |
| Eylemi buna göre koşullama | Yalnızca kendi girdilerine göre; alıcıyı konum seçer |

Karşılıklılık ancak **konumsal ve kendiliğinden** olabilir. A ile B birbirinin en
yakın komşusuysa ve ikisinin de SPI'si > 0 ise enerji iki yöne akar; hiçbir
koşullu strateji gerekmez. **Karşılıklı akış ≠ karşılıklı strateji.**

### 9.3 Ağırlıklı karşılıklılık ρ_w

Yönlü paylaşım grafiği: w_ij, pencerede i'den j'ye gönderilen enerji; kendine
kenarlar sayılmaz.

```
ρ_w = Σ_{i<j} 2·min(w_ij, w_ji) / Σ_{i≠j} w_ij        ∈ [0, 1]
```

**Neden 2·min?** {i, j} çiftinde min(w_ij, w_ji) kadar akış iki yönde de var:
"eşlenmiş" kısım. Kalan |w_ij − w_ji| tek yönlü. Her a, b ≥ 0 için
`a + b = 2·min(a, b) + |a − b|` olduğundan:

```
toplam = Σ_{i<j} (w_ij + w_ji) = Σ_{i<j} 2·min(w_ij, w_ji) + Σ_{i<j} |w_ij − w_ji|
                                 └──── karşılıklı ────┘     └─── karşılıksız ───┘
```

ρ_w karşılıklı kısmın payı: 1 her çift tam dengeli, 0 her akış tek yönlü; bütün
ağırlıklar k ile çarpılınca değişmez. **İkili karşılıklılık** miktarı yok sayar:
tersi de var olan yönlü kenarların oranı.

**Elle örnek.** Üç canlı A, B, C:

```
w_AB = 4   w_BA = 1   w_AC = 2   w_CA = 2   w_BC = 3   (w_CB = 0)          toplam = 12
{A,B}: 2·min(4, 1) = 2      {A,C}: 2·min(2, 2) = 4      {B,C}: 2·min(3, 0) = 0
ρ_w = 6/12 = 0,5      karşılıksız = 3 + 0 + 3 = 6      ikili: 5 kenardan 4'ünün tersi var ⇒ 0,8
```

### 9.4 Mekânsal boş model

ρ_w = 0,5 "yardımın yarısı karşılık buluyor" gibi okunur. Asıl soru: **yakınlık
tek başına ne kadar karşılıklılık üretirdi?** Boş model: bağışçı i'nin toplam
yardımı `G_i = Σ_j w_ij`, eşlere **temas süresiyle orantılı** dağıtılsaydı:

```
e_ij = G_i · c_ij / Σ_k c_ik          c: yönsüz temas süresi (s), §10.1
```

Her bağışçının toplamı korunur; uzun temas daha çok alır. c simetrik olduğundan
iki taraf da veriyorsa akış iki yöne olur: boş modelin ρ_w'si yapısı gereği
> 0'dır. Temas kaydı olmayan bağışçının yardımı dağıtılmaz.

**Elle örnek (devam).** c_AB = 20 s, c_AC = 20 s, c_BC = 10 s; G_A = 6, G_B = 4,
G_C = 2.

```
A (Σc = 40):  e_AB = 6·20/40 = 3,000    e_AC = 6·20/40 = 3,000
B (Σc = 30):  e_BA = 4·20/30 = 2,667    e_BC = 4·10/30 = 1,333
C (Σc = 30):  e_CA = 2·20/30 = 1,333    e_CB = 2·10/30 = 0,667            toplam = 12 ✓
ρ_w(boş) = [2·min(3; 2,667) + 2·min(3; 1,333) + 2·min(1,333; 0,667)]/12 = 9,333/12 = 0,778
```

Gözlenen 0,5 < 0,778: bu oyuncak örnekte yardım, yakınlığın öngördüğünden **daha
az** karşılıklı. Boş model olmasaydı "0,5" bir bulgu gibi görünürdü. Rapor
`share_reciprocity_excess = ρ_w − ρ_w(boş)` farkını kullanır; akraba payı için
aynı mantık `share_closekin_frac − share_closekin_null` (D2). **Sınırı:** gerçek
kural "temasla orantılı" değil "her adımda en yakın komşu"dur (hep en yakın olan
orantıdan fazlasını alır); temas 1 s'de bir, paylaşım her adımda kaydedilir. Boş
model bir yaklaşıklıktır; mutlak farktan çok koşullar arası eşleştirilmiş
karşılaştırma güvenilirdir.

## 10. Sosyal ağ analizi

*Kod: `social_graph.SocialRecorder`, `window`, `density`, `communities`, `weight_shuffled`; `civ_batch.civ_summary`*

Graf terimleri yeniyse önce §11'i oku.

### 10.1 Etkileşimlerden grafiğe

Düğümler kalıcı birey kimlikleridir (slot değil).

| Grafik | Yön | Kenar ağırlığı | Örnekleme |
|---|---|---|---|
| Temas | yönsüz | \|p_i − p_j\| ≤ 21 olduğu süre (s) | 1 s'de bir; her örnek 1 s |
| İletişim | gönderici → alıcı | Σ w_ij·(s_j1 + s_j2) · 1 s | 1 s'de bir |
| Paylaşım | bağışçı → alıcı | gönderilen enerji | her adım, kesin |

Kenarlar 300 s'lik zaman kutularında toplanır; pencereler kutulardan kurulur: ilk
üçte bir [0, 2 400) s, son üçte bir [4 800, 7 200] s (TEKNIK_KARAR §4). Temasın
çözünürlüğü 1 s: daha kısa bir temas kaçabilir ya da 1 s sayılabilir.

### 10.2 Yoğunluk, güç, kümelenme

```
yoğunluk = |E| / (n(n − 1)/2)       derece k_i = kenar sayısı       güç s_i = Σ_j w_ij
kümelenme C_i = (i'nin komşuları arasındaki kenar sayısı) / (k_i(k_i − 1)/2)
```

**Uzun pencerede yoğunluk tuzağı.** Pencerenin düğümleri, pencerede bir an bile
yaşamış herkestir. Yaşlanmayla nesil değişir; birçok çift aynı anda hiç
yaşamamıştır ve kenar kuramaz: yoğunluk sosyallik kadar **nüfus devrini** de
ölçer. Öte yandan uzun süre birlikte yaşamış çiftlerin çoğu 2 400 s içinde en az
bir kez 21 birime yaklaşabilir: ikili yoğunluk doymaya eğilimlidir. Ağırlıklı
ölçüler daha bilgilendiricidir. Kümelenme kodda hesaplanmıyor; mekânsal
grafiklerde zaten geometriden gelir (A–B ve B–C ≤ 21 ise A–C ≤ 42, üçgen
eşitsizliği). Yüksek kümelenme tek başına sosyal bir şey söylemez.

### 10.3 Modülerlik ve Louvain

```
Q = (1/2m) · Σ_{i,j} [ A_ij − k_i·k_j/(2m) ] · δ(c_i, c_j)
```

A_ij kenar ağırlığı, k_i güç, `2m = Σ_{ij} A_ij`, δ aynı topluluktaysa 1.
`k_i k_j/(2m)`, güçleri koruyan rastgele bir grafikte (konfigürasyon modeli)
i–j arasında beklenen ağırlık. Q = (topluluk içi ağırlık payı) − (aynı pay
rastgele grafikte); tek topluluk için 0, Q ≤ 1. Elle hesap §11.3'te.

En büyük Q'yu bulmak NP-zordur. **Louvain** (Blondel vd. 2008) açgözlü bir
sezgisel: (1) her düğüm kendi topluluğunda başlar, Q'yu en çok artıran komşu
topluluğa taşınır, artış kalmayınca durulur; (2) her topluluk bir "süper düğüm"
olur, 1'e dönülür. Hızlı ama sonuç düğüm sırasına bağlı: kodda seed sabit (0).
**Çözünürlük sınırı** (Fortunato & Barthélemy 2007): kabaca √(2m)'den küçük
topluluklar birleştirilebilir.

### 10.4 Boş modeller

**Rastgele grafiklerin de Q'su vardır.** Q bütün bölmeler üzerinde en büyütülünce
yapısız bir grafikte bile belirgin pozitif çıkar (Guimerà vd. 2004). Q, 0 ile değil
bir boş modelle karşılaştırılmalı:

| Boş model | Korunan | Yok edilen | Ne sorar |
|---|---|---|---|
| Ağırlık karıştırma (5 tekrar) | Düğümler, ağırlık kümesi | Kimin kimle olduğu (mekân dahil) | Yapı rastgeleden farklı mı? Zayıf: neredeyse her mekânsal sistem geçer |
| Ekolojik: **NONE** | Aynı dünya, besin, yaşlanma, mimari, seed | İletişim ve paylaşım | Sosyal yetenekler hareket ve besinin ürettiği yapıya bir şey **ekliyor** mu? |

Canlılar besinin bol olduğu yerde toplanır, yavrular ebeveynin yanında doğar:
sosyal yetenek olmadan da temas toplulukları oluşur. **"Yakın olmak" ≠
"topluluk" ≠ "sosyal grup".** Betimsel karşılaştırma Q(FULL) − Q(NONE), seed'e
göre eşleştirilmiş; GA 0'ı içerirse "temas topluluklarını sosyal yetenekler değil
hareket ve besin üretiyor" denir (TEKNIK_KARAR §5).

### 10.5 Operasyonel tanımlar

Bir kelime bulgu olarak kullanılmadan önce onu ölçen bir işlem tanımlanmalı.
V0.4'te "lider", "arkadaş", "aile", "medeniyet" ölçülmedikçe kullanılmaz.

| Kelime | Olası operasyonel tanım | V0.4'te |
|---|---|---|
| Arkadaş | Temas süresi birden çok 300 s kutusunda boş modelin üstünde kalan çift | Ölçülmüyor |
| Aile | Soy kaydına göre yakın akraba grubu (≤ 2 nesil) | Soy ölçüsü var; davranışsal "aile" yok |
| Lider | Hareket yönü, diğerlerinin **sonraki** yönünü öngören birey | Ölçülmüyor |
| Medeniyet | Tanım yok | Yalnızca sürüm adı |

## 11. Graf teorisi temelleri

*Kod: `social_graph.undirected`, `density`, `reciprocity_binary`*

### 11.1 Tanımlar

- **Graf** G = (V, E), n = |V|. **Yönsüz kenar** {i, j}; **yönlü** (i, j), i'den
  j'ye. **Ağırlıklı:** her kenarda bir w_ij > 0.
- **Komşuluk matrisi** A (n × n): kenar varsa A_ij = 1 (ya da w_ij), yoksa 0;
  yönsüzde simetrik.
- **Derece** `k_i = Σ_j A_ij`; yönlüde çıkış Σ_j A_ij, giriş Σ_j A_ji; ağırlıklıda
  aynı toplam **güç**. **El sıkışma:** `Σ_i k_i = 2|E|`.
- **Yol:** ardışık düğümleri kenarla bağlı dizi; **uzaklık** en kısa yolun kenar
  sayısı. **Bağlı bileşen:** aralarında yol olan düğümlerin en büyük kümesi
  (yönlüde zayıf / güçlü bağlılık).
- **Yönlüden yönsüze:** `w_ij + w_ji` (koddaki `undirected`).

### 11.2 Örnek grafik

Beş düğüm, beş kenar: 1–2, 1–3, 2–3, 3–4, 4–5. Bir üçgen, ona köprüyle bağlı bir
çift.

```
      1  2  3  4  5
 1  [ 0  1  1  0  0 ]          1 ── 2
 2  [ 1  0  1  0  0 ]           \  /
 3  [ 1  1  0  1  0 ]            3 ── 4 ── 5
 4  [ 0  0  1  0  1 ]
 5  [ 0  0  0  1  0 ]

dereceler   k = (2, 2, 3, 2, 1)        Σk = 10 = 2·5 ✓
yoğunluk    5 / (5·4/2) = 0,5          bileşen 1          uzaklık(1, 5) = 3  (1–3–4–5)
kümelenme   C₁ = C₂ = 1;  C₃ = 1/3 (komşuları 1, 2, 4: üç çiftten yalnızca 1–2 bağlı);
            C₄ = 0;  C₅ tanımsız (k = 1; networkx 0 alır)
```

**Yönlü hali:** 1→2, 2→1, 1→3, 3→2, 3→4, 4→3, 5→4 (7 kenar). Tersi de olanlar
1→2, 2→1, 3→4, 4→3 ⇒ ikili karşılıklılık 4/7 ≈ 0,571.

### 11.3 Modülerliği elle hesaplamak

c topluluğunda L_c iç kenar sayısı (ağırlığı), d_c derecelerin toplamı olsun:

```
Σ_{i,j∈c} A_ij = 2·L_c   (her iç kenar iki kez)        Σ_{i,j∈c} k_i k_j = (Σ_{i∈c} k_i)² = d_c²
⇒  Q = (1/2m)·Σ_c [2L_c − d_c²/(2m)] = Σ_c [ L_c/m − (d_c/2m)² ]
```

§11.2'de m = 5, 2m = 10:

```
{1,2,3} | {4,5} :  c₁: L = 3, d = 7  →  3/5 − (7/10)² = 0,60 − 0,49 = 0,11
                   c₂: L = 1, d = 3  →  1/5 − (3/10)² = 0,20 − 0,09 = 0,11      Q = 0,22
{1,2} | {3,4,5} :  c₁: L = 1, d = 4  →  0,20 − 0,16 = 0,04
                   c₂: L = 2, d = 6  →  0,40 − 0,36 = 0,04                      Q = 0,08
tek topluluk     :  L = 5, d = 10    →  1 − 1 = 0
herkes tek başına:  Σ −(k_i/10)² = −(4 + 4 + 9 + 4 + 1)/100 = −0,22
```

Üçgeni ayıran bölme en iyisi; Louvain de onu bulur. 3–4 kenarı topluluklar
arasındaki köprüdür. (networkx aynı değerleri veriyor: 0,22 ve 0,08.)

## 12. Çoklu ajan sistemlerine giriş

*Kod: `brain/social.py` (SIGNALER kontrolü), `comm.py`*

### 12.1 Merkezsizlik, durağan olmama, kredi ataması

**Merkezsiz kısmi gözlem.** Her canlı kendi POMDP'sindedir (§2) ama dünyayı
paylaşır: kısmi gözlemli stokastik oyun. Ortak bir ödül paylaşsalardı merkezsiz
POMDP (Dec-POMDP) olurdu; onu en iyi çözmek bile son derece zordur (Bernstein vd.
2002). AETHER'de ortak ödül yok: her soy kendi üremesi için seçilir.

**Durağan olmama.** Bir canlının bakışından diğerleri çevrenin parçasıdır. Yaşam
içinde ağırlıkları sabit ama durumları değişir; nesiller boyunca politikaları
evrimleşir. Uyum sağlanan "çevre" hareket eder: Kızıl Kraliçe, V0.3 §4'teki
frekans bağımlılığının çok ajanlı hali.

**Kredi ataması.** Evrim krediyi yalnızca yaşam boyu üreme üzerinden dağıtır:
genom başına tek sayı, adım başına sinyal yok. Başkasına yarayan bir davranışın
(alıcıya yol gösteren bir sinyal) kredisi göndericiye gitmez; akraba değilse hiç
gitmez (§7). "Yardımcı sinyalin" evrimleşmesi bu yüzden zordur.

### 12.2 Lewis sinyal oyunları

Lewis (1969): doğa bir durum seçer (t₁, t₂; eşit olasılık). Gönderici durumu
görür, bir sinyal yollar (m₁, m₂). Alıcı yalnızca sinyali görür, bir eylem seçer
(a₁, a₂). Eylem durumla eşleşirse **ikisi de** 1 kazanır (ortak çıkar).

| Denge | Gönderici | Alıcı | Getiri | I(durum; sinyal) |
|---|---|---|---|---|
| Ayıran (sinyal sistemi) | t₁→m₁, t₂→m₂ (ya da tersi) | m₁→a₁, m₂→a₂ | 1 | 1 bit |
| Havuzlayan (pooling) | Hep m₁ | Sinyali yok sayar, hep a₁ | 0,5 | 0 |

İki sinyal sistemi var; hangisinin seçileceği keyfi: anlam **uzlaşımsaldır**
(§4.2). **Havuzlayan denge de bir Nash dengesidir:** gönderici sinyalini
değiştirmiyorsa alıcının dinlemesi boşunadır; alıcı dinlemiyorsa sinyal
değiştirmek boşunadır. Bu en basit ortak çıkarlı oyunda replikatör dinamiği
genellikle sinyal sistemlerine gider (Skyrms 2010). Daha çok durum, eşit olmayan
olasılıklar, gürültü ya da çıkar çatışması varken popülasyon bilgisiz ya da kısmen
bilgili dengelerde kalabilir.

**AETHER, Lewis oyunu değil.** Çıkarlar ortak değil: besini duyurmak, aynı besin
için rakip çağırmaktır. Sinyalin bedeli var, en ucuz sinyal sessizlik; alıcının
başarısı göndericiye yaramaz (akraba değilse). Sessiz, bilgisiz bir havuzlayan
durum doğal beklentidir (TEKNIK_KARAR §1, A1–A2). **Sessizlik neredeyse
yutucudur:** `max(0, tanh(y))` yüzünden ön aktivasyon olağan her girdide negatifse
sinyal **tam** 0'dır ve küçük mutasyonlar onu 0'da tutar. Uyum yüzeyi orada
düzdür; seçilim yeni bir sinyali "göremez".

### 12.3 Sinyal maliyeti ve dürüstlük

Çıkarlar çatışırken sinyal neden dürüst olsun? **Handikap ilkesi** (Zahavi 1975;
Grafen 1990): bedel göndericinin durumuna bağlıysa, öyle ki güçlü sinyal yalnızca
"iyi durumdakine" değiyorsa, dürüst sinyalleşme kararlı olabilir. AETHER'de bedel
`c_s·Σs` herkes için aynı, durumdan bağımsız. Farklı bedel ancak dolaylı gelebilir:
tok bir gönderici için bir enerji biriminin uyum değeri daha küçüktür (§5.3). Bu
bir olasılık, öngörü değil (bkz. görev B1).

### 12.4 Evrim ve yaşam içi öğrenme

İki zaman ölçeği var. **Evrim:** genom (ağırlıklar), nesiller arasında, mutasyon
ve seçilimle. **Yaşam içi öğrenme:** bir yaşam içinde ağırlıkların (plastisite)
ya da durumun değişmesi. AETHER'de ağırlık değişimi **yok**; tek yaşam içi uyum
RNN'in h dinamiği (hızlı, geçici, kalıtılmaz). Ödül sinyali, taklit, kültürel
aktarım yok; sinyaller alıcının ağırlıklarını değil yalnızca o anki girdisini
değiştirir. Baldwin etkisi gibi öğrenme–evrim etkileşimleri ortaya çıkamaz.

## 13. V0.4 modelinin matematiği

### 13.1 Yaşlanma: Gompertz

*Kod: `aging.py` — `hazard`, `cumulative_hazard`, `survival`, `step_death_prob`, `aging_deaths`, `median_lifespan`, `mean_lifespan`*

**Neden?** V0.3'te ölüm yalnızca açlıktandı. Besin bolken kapasite dolunca kimse
ölmüyor, slot boşalmıyor, kimse doğamıyordu: evrim duruyordu (V0.3_RAPOR §3.8).
Yaşlanma nesil devrini garanti eder.

```
h(a) = α·e^{βa}                           α = 10⁻⁴ /s,  β = 1/200 /s     anlık ölüm hızı (tehlike)
H(a) = ∫₀ᵃ h(u) du = (α/β)·(e^{βa} − 1)    birikimli tehlike
S(a) = e^{−H(a)}                          a yaşına kadar hayatta kalma
```

**S neden e^{−H}?** a'ya kadar yaşamış birinin [a, a + da)'da ölme olasılığı
h(a)·da: `dS = −h·S·da` ⇒ `d(ln S)/da = −h` ⇒ S = e^{−H}. Risk her
`ln 2/β ≈ 138,6` s'de ikiye katlanır.

**Kesin adım olasılığı ve teleskop.**

```
q(a) = 1 − S(a + Δt)/S(a) = 1 − e^{−[H(a + Δt) − H(a)]}
Π_{k=0}^{n−1} (1 − q(kΔt)) = Π_k e^{−[H((k+1)Δt) − H(kΔt)]} = e^{−[H(nΔt) − H(0)]} = S(nΔt)
```

Ara terimler birbirini götürür: ayrık benzetim S'yi adım sınırlarında
**yaklaşıklık hatası olmadan** üretir. Saf Euler `q ≈ h(a)·Δt` her adımda O(Δt²)
hata yapar ve hata birikir. Kod `1 − e^{−x}`'i `−expm1(−x)` ile hesaplar: q ~ 10⁻⁶
iken `1 − 0,999997` gibi bir çıkarma anlamlı basamakları yok ederdi.

**Medyan ve ortalama ömür.**

```
S(a) = 1/2 ⇔ H(a) = ln 2 ⇔ e^{βa} = 1 + β·ln 2/α  ⇒  a_med = ln(1 + β·ln 2/α)/β
β·ln 2/α = 0,005·0,6931/10⁻⁴ = 34,66   ⇒   a_med = ln 35,66 / 0,005 = 3,574/0,005 ≈ 714,8 s

E[T] = ∫₀^∞ S(a) da        (T ≥ 0 için: ∫₀^∞ ∫_a^∞ f(t) dt da = ∫₀^∞ t·f(t) dt)
     = (1/β)·e^{α/β}·E₁(α/β),   α/β = 0,02,  E₁(0,02) ≈ 3,355   ⇒   E[T] ≈ 200·1,0202·3,355 ≈ 684,5 s
```

E₁ üstel integral; kod aynı değeri yamuk kuralıyla bulur. Ortalama < medyan:
dağılım sola çarpık, ölümler yaşlılıkta yığılır, ince bir erken ölüm kuyruğu
ortalamayı aşağı çeker.

**Sayılarla** (yalnızca yaşlanma):

| a (s) | h(a) (1/s) | S(a) | q (adım, Δt = 1/30 s) |
|---|---|---|---|
| 0 | 1,0·10⁻⁴ | 1 | 3,3·10⁻⁶ |
| 300 | 4,5·10⁻⁴ | 0,933 | 1,5·10⁻⁵ |
| 600 | 2,0·10⁻³ | 0,683 | 6,7·10⁻⁵ |
| 715 | 3,6·10⁻³ | 0,500 | 1,2·10⁻⁴ |
| 900 | 9,0·10⁻³ | 0,169 | 3,0·10⁻⁴ |
| 1 200 | 4,0·10⁻² | 3,2·10⁻⁴ | 1,3·10⁻³ |

**Rakip riskler.** Açlık ayrı bir tehlike; bağımsızlarsa tehlikeler toplanır,
hayatta kalmalar çarpılır: `S_toplam = S_yaş·S_açlık`. Ölüm nedeni ayrı kaydedilir
(`death_cause`). **Devir hızı (Little yasası):** kapasite K dolu ve herkes
yaşlılıktan ölüyorsa, durağan durumda ölüm (= doğum) hızı `K/E[T]`; K = 60 için
`60/684,5 ≈ 0,088` /s, dakikada ~5 doğum. Yaşlanma bağlayıcı kapasitede bile bir
**taban** devir hızı garanti eder.

**Rastgele sayılar.** Kapalıyken hiç sayı çekilmez: eski davranış bit düzeyinde
aynı. Açıkken her adımda **kapasite kadar** uniform çekilir, yaşayan sayısından
bağımsız; akış tüketimi sabit kalır, fork kolları arasında hizasını korur.

### 13.2 İletişim kanalı

*Kod: `comm.py` — `CommConfig`, `CommChannel.emit`, `receive`, `cost_rate`*

Her canlı iki sürekli sinyal yayar, s_k ∈ [0, 1). Alıcı i, menzildeki
(d ≤ R_c = 150) her j ≠ i göndericiden:

```
w_ij  = 1 − d_ij/R_c                                     doğrusal sönüm
r_ik  = kırp( tanh(Σ_j w_ij·s_jk) + ε_ik, −1, 1 )        ε ~ N(0, σ²), σ = 0,05
v_i   = Σ_j w_ij·(s_j1 + s_j2)·(p_j − p_i)/d_ij          ses vektörü
yön_i = [açı(v_i) − θ_i]/π ∈ [−1, 1]                      θ_i: canlının yönü; hiç duyulmadıysa 0
```

- **Sesler toplanır, tanh doyurur:** kalabalık daha yüksek duyulur ama r ≤ 1;
  birkaç yüksek sesli göndericiden sonrası sayılamaz.
- **Kimlik yok:** alıcı yalnızca toplam yoğunluğu ve ağırlıklı ortalama yönü duyar;
  eşit güçte, zıt yönlü iki gönderici yönü sıfırlar.
- **Zamanlama:** adım t'nin sonunda yayılan sinyal t + 1 + gecikme adımında alınır
  (doğal gecikme 1 adım ≈ 33 ms; ek gecikme bir tamponla). Bir adımdaki bütün
  alımlar **tek bir anlık görüntüden** hesaplanır; işlem sırası sonucu değiştirmez.
- **Paket kaybı:** menzildeki her (gönderici, alıcı) çifti bağımsız olarak p
  olasılıkla düşer; çekiliş yalnızca p > 0 iken.
- **Maliyet:** yaşayan her gönderici `c_s·Σ_k s_k` E/s öder, c_s = 0,3.
- **Modlar:** "on" normal; "off" alım tam 0 (gürültü bile yok), maliyet 0;
  "scrambled" sinyaller her adımda göndericiler arasında karıştırılır (§4.6).

**Sayılarla: maliyet.** s = (0,5; 0,2) ⇒ 0,21 E/s; 600 s'de 126 E, yani ~5 besin.
İki kanal 1'e yakınken ~0,6 E/s, bazal maliyetin (1 E/s) %60'ı. Sessizlik
bedavadır.

**Sayılarla: alım.** Alıcı başlangıçta, θ = 0 (+x ekseni). A (0, 30)'da,
s = (0,8; 0); B (120, 0)'da, s = (0,5; 0,5).

```
w_A = 1 − 30/150 = 0,8             w_B = 1 − 120/150 = 0,2
kanal 1: tanh(0,8·0,8 + 0,2·0,5) = tanh(0,74) = 0,629      kanal 2: tanh(0,2·0,5) = tanh(0,10) = 0,100
ses: A 0,8·0,8 = 0,64 yönü (0, 1);   B 0,2·1,0 = 0,20 yönü (1, 0)   ⇒   v = (0,20; 0,64)
açı = atan2(0,64; 0,20) = 72,6° = 1,268 rad   ⇒   yön girdisi = 1,268/π = 0,404
```

Üstüne her kanala N(0, 0,05²) gürültü eklenir. Kaba kural: tek bir göndericinin
sessizlikten ayırt edilmesi için `w·s ≳ 2σ = 0,1` gerekir; s = 0,5 ise w > 0,2,
yani d < 120.

### 13.3 Enerji paylaşımı ve defter

*Kod: `sharing.py` — `ShareConfig`, `nearest_partner`, `transfer`; `ledger.py` — `EnergyLedger.closure_error`*

```
istenen_i = pay_i·r_max·Δt                         pay_i = max(0, tanh(y₅)) ∈ [0, 1),  r_max = 10 E/s
gönder_i  = min( istenen_i, E_i, (E_max − E_j)/η )  j: i'nin en yakın komşusu (≤ 21)
E_i ← E_i − gönder_i,     E_j ← E_j + η·gönder_i,     kayıp_i = (1 − η)·gönder_i      (η = 0,9)
```

**Neden (E_max − E_j)/η?** Alıcıya η·gönder ulaşır; tavanı aşmaması için
`η·gönder ≤ E_max − E_j`. Tavanda enerji boşa gitmez; bağışçı, alıcının
alamayacağı enerji için ödemez. **Korunum:**
`ΔΣE = −gönder + η·gönder = −(1 − η)·gönder ≤ 0`. η ≤ 1 zorunlu (`ShareConfig`
denetler): **paylaşım enerji yaratamaz.**

**Sayılarla.** Δt = 1/30 s ⇒ adım başına en fazla 0,333 E. Pay çıkışı 0,6 ⇒
istenen 0,2 E/adım (6 E/s). Alıcı E = 50: gönder 0,2, ulaşan 0,18, kayıp 0,02.
Alıcı E = 99,9: sınır 0,1/0,9 = 0,111 ⇒ gönder 0,111, ulaşan 0,1 (tam 100), kayıp
0,011. Alıcı E = 100: gönder 0.

**Sıra ve kimlik.** Alıcılar paylaşım aşamasının başında, o anki konumlara göre
bir kez belirlenir. Bağışçılar artan slot sırasıyla işlenir; her aktarım
sonrakilerin gördüğü enerjiyi günceller (önce alan biri daha çok verebilir, önce
dolan alıcı sonrakileri sınırlar). Sıra sabit, sonuç deterministik. Yalnızca
`KIND_NEURAL` paylaşır; bedavacının pay çıkışı 0'a zorlanır, kural tabanlılar
paylaşmaz. **Herkes alabilir**, bedavacılar dahil.

**Defterin kapanış denklemi:**

```
Σ E_son = Σ E_başlangıç + U − B − M − C − S − L − Z − A + D
```

| Terim | Anlamı |
|---|---|
| E_başlangıç | Kurucuların başlangıç enerjisi (yavruların enerjisi iç aktarımdır) |
| U = G − W | Faydalı kazanç: brüt yenen (yenen · 25) eksi tavanda kırpılan israf |
| B, M | Bazal Σ c₀·Δt ve hareket Σ c₁·v²·Δt |
| C | Üremede kaybolan (doğum başına 10); yavruya aktarılan 40 içeride kalır |
| S | Sinyal maliyeti Σ c_s·Σ_k s_k·Δt |
| L | Paylaşım kaybı Σ (1 − η)·gönder; share_out − share_in = L, gerisi iç aktarım |
| Z | Tehlikeli bölgelerin ek bazal maliyeti |
| A | Yaşlılıktan ölenin ölüm anındaki enerjisi (sistemden çıkar) |
| D | Açlık ölümünde eksi bakiye (E < 0, 0'a çekilir; MATEMATIK_V02 §1) |

Defter yalnızca gözlemler, hiçbir sayıyı değiştirmez. `closure_error` sağ taraf
ile gerçek toplam arasındaki farktır; testler bunun kayan nokta yuvarlaması
düzeyinde kaldığını denetler.

### 13.4 Paylaşma eğilimi indeksi (SPI)

*Kod: `brain/social.share_propensity` (kardeşi: `signal_level`)*

SPI bir **genotip yoklamasıdır**: ağ standart bir durumda çalıştırılır.

```
x(E) = (E, 0, 0, 1 − 2r/R, 0, 0,3, 0, 0, 0)       2r = 14, R = 130  ⇒  1 − 14/130 ≈ 0,892
SPI(g) = (1/3)·Σ_{E ∈ {0,3; 0,6; 0,9}} max(0, tanh(y₅(x(E); g)))        (h = 0)
```

Okunuşu: komşu tam önde ve temas mesafesinde (açı 0), besin yok, sinyal yok, hız
0,3·v_max; üç enerjide ortalama paylaş çıkışı. SPI ∈ [0, 1);
`ΔSPI = SPI(son yaşayan neural bireyler) − SPI(kurucular)`.

**Neden yoklama?** Gerçek paylaşım bağlama bağlıdır (komşu var mı, besin
görülüyor mu, sinyaller, h); komşular seyrekleşince aynı genotip daha az paylaşır.
Yoklama "genotip değişti" ile "bağlam değişti"yi ayırır. Bedeli: tek bir standart
durumu ölçer; gerçekte alıcı gürültüsü hiç tam 0 değildir, yoklamada 0'dır.

**Neden nötr kontrol?** y₅ gizli katmanı diğer çıkışlarla paylaşır (pleiotropi,
MATEMATIK_V03 §9). Hareket ve yeme üzerindeki seçilim W_x ve b'yi değiştirir, SPI
yan etki olarak değişir; buna sürüklenme eklenir. SHARE-OFF'ta paylaşımın etkisi
yok: oradaki ΔSPI "yan etki + sürüklenme"dir. Birincil ölçüt
**C1 = ΔSPI(FULL) − ΔSPI(SHARE-OFF)**.

**Taban etkisi.** max(0, ·) yüzünden SPI 0'ın altına inemez. Kurucu genomlarının
yoklaması (başlangıç koşulu; 5 rastgele kurucu kümesi, 150 genom): ortalama
≈ 0,14, %37'si tam 0, medyan ≈ 0,05. Aşınma için alan sınırlı; genotiplerin bir
kısmı zaten tabanda. Seçilim diferansiyeli `price_spi` §8'de.

### 13.5 Nedensel müdahale (fork) ve ortak rastgele sayılar

*Kod: `civ_batch.fork_metrics`, `_apply_arm`, `invasion_task`; `CivWorld.__init__` (RNG akışları)*

Koşu bitince dünyanın **tam kopyası** alınır: konumlar, genomlar, h'ler, iletişim
tamponu, RNG durumları (§2.1: tam durum Markov'dur). Her kol aynı durumdan 600 s
koşar: bozulmamış, kanal kesik, karıştırılmış, paylaşım kapalı, hafıza sıfırlanan,
hafıza karıştırılan (koşula göre). Seed k için
`Δ_k = Y_k(bozulmamış) − Y_k(müdahale)`, Y = beslenme/birey-saniye. Aynı
başlangıç, aynı gelecek rastgeleliği: fark yalnızca müdahaleden gelir. Δ_k, **o
evrimleşmiş popülasyonda** yeteneğin nedensel katkısıdır (do-operatörü); 30
seed'in eşleştirilmiş t-GA'sı raporlanır. FULL ile COMM-OFF'u karşılaştırmak
"farklı koşulda evrimleşmek" ile "anlık etkiyi" karıştırır; fork yalnızca
ikincisini ölçer: bu popülasyon bu yeteneği **şu an** kullanıyor mu?

**Ortak rastgele sayılar (CRN) varyansı düşürür:**

```
Var(Y₁ − Y₀) = Var(Y₁) + Var(Y₀) − 2·Cov(Y₁, Y₀) = 2σ²(1 − ρ)      (eşit varyansta)
```

Bağımsız koşularda ρ = 0, fark varyansı 2σ². Aynı durum ve sayılar ρ'yu yükseltir;
örnek: ρ = 0,9 ⇒ 0,2σ², aynı kesinlik için 10 kat daha az seed (açıklayıcı sayılar).

**Sınırlar.** (1) **Akışlar ayrı:** `SeedSequence(seed).spawn(7)` = başlangıç,
besin, beyin, üreme, mutasyon, iletişim, yaşlanma. Bir kol bir akıştan farklı
sayıda sayı çekerse yalnızca o akış hizasını kaybeder: karıştırma kolu iletişim
akışından permütasyon çeker, o kolda alıcı gürültüsü dizisi farklılaşır. Hafıza
karıştırma kendi üretecini (seed + 99) kullanır ki beyin akışını bozmasın.
(2) **Kollar ayrışır:** davranış farklılaşınca durumlar farklılaşır; besin doğum
sayısı mevcut besine bağlı, `λ·(1 − F/K)`, yani aynı sayılar farklı durumlarda
kullanılır. Kaotik ayrışma ρ'yu zamanla düşürür; 600 s bir uzlaşma. (3) **Etki
koşullu:** Δ, 7 200 s'deki duruma koşulludur.

### 13.6 Uzamsal indeksleme

*Kod: `spatial.py` — `cross_pairs`, `self_pairs`, `nearest_visible_sparse`, `collisions_sparse`; `SimConfig.neighbor_search`*

Algı, çarpışma, beslenme, iletişim, paylaşım hep "kim kime yakın?" sorusudur.
Tüm çiftleri yayınlamak N(N − 1)/2 çift demektir: O(N²) zaman ve bellek;
N = 1 000'de her adım ~5·10⁵ çift. **KD-ağacı** O(N log N)'de kurulur; yarıçap
sorgusu menzil içindeki **aday** çiftleri döndürür (yarıçap `r·(1 + 10⁻⁹) + 10⁻⁹`:
yuvarlama payıyla gerçek kümenin üst kümesi). Kesin süzme yayınlı sürümle aynı
ifadelerle yapılır.

**Sayılarla: kaç aday?** Sorgu başına ≈ ρ·πr², ρ = N/alan. 700 000 birim²,
N = 1 000 ⇒ ρ = 1/700: görüş (r = 130) ≈ 76 aday (999 yerine), iletişim (r = 150)
≈ 101, temas/paylaşım (r = 21) ≈ 2. **Dikkat:** dünya sabitken aday sayısı N ile
artar; toplam iş yine ~N²'dir, yalnızca `πr²/alan` çarpanıyla küçülür (görüş için
~1/13). KD-ağacı sabit çarpanlı bir hızlanmadır, asimptotik değil.

**Ölçülen** (`results/v0.4/performance.json`, başsız, tam V0.4, ms/adım):

| N | tüm çiftler | KD-ağacı | hızlanma |
|---|---|---|---|
| 30 | 0,84 | 0,94 | 0,9 (ağaç kurma yükü baskın) |
| 240 | 22,5 | 5,3 | 4,2 |
| 1 000 | 295,8 | 56,6 | 5,2 |

**Neden bit düzeyinde aynı?**

1. **Eleman bazlı işlemler şekilden bağımsız:** çıkarma, `hypot`, `arctan2`,
   karşılaştırma her eleman için ayrı hesaplanır; aynı iki sayı 10⁶'lık bir dizide
   de 76'lık bir listede de aynı sonucu verir.
2. **Kesin süzme aynı ifadelerle:** adaylar üst küme, hiçbir gerçek çift kaçmaz;
   aynı ifadeler aynı çiftleri kabul eder.
3. **"En yakın, eşitlikte küçük indeks"** `lexsort` ile; yayınlı sürümün seçimiyle
   aynı.
4. **Toplama sırası korunur.** Kayan nokta toplaması birleşmeli değildir:
   `(0,1 + 0,2) + 0,3 = 0,6000000000000001` ama `0,1 + (0,2 + 0,3) = 0,6`. Yayınlı
   çarpışma çözücüsü düzeltmeleri bir eksen boyunca sırayla toplar (çakışmayan
   çiftlerin katkısı 0, x + 0 = x tam); seyrek sürüm `np.add.at` ile aynı (i, j)
   sırasında toplar. Aynı sıra, aynı yuvarlama.

`tests/test_spatial.py` iki yolu rastgele durumlarda ve uzun koşularda
karşılaştırır. Bu bir teorem değil, bu NumPy derlemesinde testle doğrulanmış bir
eşitliktir (§14).

## 14. Varsayımlar ve sınırlar

| Varsayım | Sonucu | Gelecekte |
|---|---|---|
| Alıcıyı yalnızca konum seçer; kimlik girdisi yok | Eşleşme yalnızca mekândan; doğrudan karşılıklılık imkânsız | Alıcı seçme çıkışı, tanıma işareti |
| Alıcının enerjisi görünmez | İhtiyaca göre koşullama ancak sinyal yoluyla | Komşu durumu girdisi |
| η = 0,9 sabit | Ham enerjide b/c < 1: Hamilton ve TFT koşulları sağlanamaz | Durum bağımlı verim |
| Elman RNN, Δt = 1/30 s | Saniyelik hafıza ρ(W_h) ≈ 1 ister; sürüklenmeyle zor | GRU/LSTM; seyrek karar adımı |
| Ağırlıklar yaşam boyu sabit | Yaşam içi öğrenme, taklit, kültür yok | Plastisite |
| Sinyal bedeli durumdan bağımsız | Handikap mekanizması zayıf | Duruma bağlı bedel |
| Yön girdisinde 0 iki anlamlı | "Duyulmadı" ile "tam önde" karışır | Ayrı "duydu" girdisi |
| SPI tek bağlamlı; max(0, ·) tabanı | Gerçek paylaşımı tam temsil etmez; aşınma alanı sınırlı | Çok bağlamlı yoklama |
| MI örnekleri ilişkili; 4 düzeyli nicemleme | p-değerleri iyimser, yanlılık düzeltmeden büyük; MI bir alt sınır | Blok örnekleme, sürekli tahminciler |
| Temas 1 s'de bir; pencereler nesil değişimini içerir | Kısa temaslar kaçar; boş model yaklaşık; yoğunluk nüfus devrine bağlı | Adım düzeyinde temas; birlikte yaşama süresine göre normalleştirme |
| Louvain sezgisel, çözünürlük sınırı | Q tek başına yorumlanmaz; NONE ile karşılaştırılır | Çok ölçekli yöntemler |
| Fork 600 s, kollar ayrışır | CRN faydası zamanla azalır; karıştırma kolunda iletişim akışı hizasını kaybeder | Kısa ve uzun ufuklu fork'lar |
| Yaşlanmada yaş, adım sonundaki zamandan ölçülür | Bir adımlık (1/30 s) kayma: tehlike göreli ~e^{βΔt} − 1 ≈ 1,7·10⁻⁴ büyük, ihmal edilebilir | — |
| Strateji türü mutasyona uğramaz | Bedavacı tür yalnızca ekilir (Deney E); "doğal" bedavacılar SPI'si 0'a inen neural bireylerdir | Tür geçiş mutasyonu |
| Kapasite küresel | Slot rekabeti küresel; Taylor iptali kısmen kırılır (§7.4) | Yerel kapasite |
| KD-ağacı bit eşitliği testle doğrulandı | Başka NumPy sürümü ya da CPU'da (SIMD yolları) garanti değil | Platform testleri |

---

## Kaynaklar

*V0.4'te künyeler hafızadan derlenmişti. V0.5'te (2026-12-01) her künye Crossref DOI
kayıtları, yayıncı sayfaları ve Open Library ile tek tek kontrol edildi
([HATA_KAYDI.md](HATA_KAYDI.md#h-04-kay)). Sonuç:*

- *28 künyeden 27'si doğruydu.*
- *Singh ve ark. 1994'e yayın yeri ve sayfalar eklendi.*
- *Metinde atıflanan ama listede olmayan Hamilton 1970 eklendi.*
- *Gompertz 1825, Hamilton 1964 ve Miller 1955 tamamlandı.*
- *Doğrulanabilen her kaynağın DOI'si eklendi.*
- *⚠ işareti tam doğrulanamayan alanı gösterir.*

- Axelrod, R. & Hamilton, W. D. (1981). The evolution of cooperation. *Science* 211: 1390–1396. doi:10.1126/science.7466396
- Bengio, Y., Simard, P. & Frasconi, P. (1994). Learning long-term dependencies with gradient descent is difficult. *IEEE Trans. Neural Networks* 5: 157–166. doi:10.1109/72.279181
- Bernstein, D. S., Givan, R., Immerman, N. & Zilberstein, S. (2002). The complexity of decentralized control of Markov decision processes. *Math. Oper. Res.* 27: 819–840. doi:10.1287/moor.27.4.819.297
- Blondel, V. D., Guillaume, J.-L., Lambiotte, R. & Lefebvre, E. (2008). Fast unfolding of communities in large networks. *J. Stat. Mech.* P10008. doi:10.1088/1742-5468/2008/10/P10008
- Cover, T. M. & Thomas, J. A. (2006). *Elements of Information Theory*, 2. baskı. Wiley-Interscience. ISBN 978-0-471-24195-9, doi:10.1002/047174882X
- Elman, J. L. (1990). Finding structure in time. *Cognitive Science* 14: 179–211. doi:10.1207/s15516709cog1402_1
- Fletcher, J. A. & Doebeli, M. (2009). A simple and general explanation for the evolution of altruism. *Proc. R. Soc. B* 276: 13–19. doi:10.1098/rspb.2008.0829
- Fortunato, S. & Barthélemy, M. (2007). Resolution limit in community detection. *PNAS* 104: 36–41. doi:10.1073/pnas.0605965104
- Gompertz, B. (1825). On the nature of the function expressive of the law of human mortality, and on a new mode of determining the value of life contingencies. *Phil. Trans. R. Soc. Lond.* 115: 513–583. doi:10.1098/rstl.1825.0026
- Grafen, A. (1990). Biological signals as handicaps. *J. Theor. Biol.* 144: 517–546. doi:10.1016/S0022-5193(05)80088-8
- Guimerà, R., Sales-Pardo, M. & Amaral, L. A. N. (2004). Modularity from fluctuations in random graphs and complex networks. *Phys. Rev. E* 70: 025101. doi:10.1103/PhysRevE.70.025101
- Hamilton, W. D. (1964). The genetical evolution of social behaviour. I & II. *J. Theor. Biol.* 7: 1–16, 17–52. doi:10.1016/0022-5193(64)90038-4, doi:10.1016/0022-5193(64)90039-6
- Hamilton, W. D. (1970). Selfish and spiteful behaviour in an evolutionary model. *Nature* 228: 1218–1220. doi:10.1038/2281218a0 *(V0.5'te eklendi; metinde atıflıydı)*
- Kaelbling, L. P., Littman, M. L. & Cassandra, A. R. (1998). Planning and acting in partially observable stochastic domains. *Artificial Intelligence* 101: 99–134. doi:10.1016/S0004-3702(98)00023-X
- Lewis, D. (1969). *Convention: A Philosophical Study*. Harvard University Press, Cambridge, MA. (DOI yok; Open Library, LCCN 69012727)
- Maynard Smith, J. & Price, G. R. (1973). The logic of animal conflict. *Nature* 246: 15–18. doi:10.1038/246015a0
- Miller, G. A. (1955). Note on the bias of information estimates. In H. Quastler (ed.), *Information Theory in Psychology: Problems and Methods*, 95–100. Free Press, Glencoe, IL. ⚠ *Sayfa aralığı kitabın kendisinden değil, onu atıflayan bir makalenin kaynakçasından doğrulandı (Panzeri ve ark. 2007, doi:10.1152/jn.00559.2007); kitap ve bölüm varlığı doğrulandı.*
- Newman, M. E. J. (2006). Modularity and community structure in networks. *PNAS* 103: 8577–8582. doi:10.1073/pnas.0601602103
- Nowak, M. A. (2006). Five rules for the evolution of cooperation. *Science* 314: 1560–1563. doi:10.1126/science.1133755
- Nowak, M. A., Tarnita, C. E. & Wilson, E. O. (2010). The evolution of eusociality. *Nature* 466: 1057–1062. doi:10.1038/nature09205
- Queller, D. C. (1985). Kinship, reciprocity and synergism in the evolution of social behaviour. *Nature* 318: 366–367. doi:10.1038/318366a0
- Queller, D. C. (1992). A general model for kin selection. *Evolution* 46: 376–380. doi:10.1111/j.1558-5646.1992.tb02045.x
- Shannon, C. E. (1948). A mathematical theory of communication. *Bell System Technical Journal* 27: 379–423, 623–656. doi:10.1002/j.1538-7305.1948.tb01338.x, doi:10.1002/j.1538-7305.1948.tb00917.x
- Singh, S. P., Jaakkola, T. & Jordan, M. I. (1994). Learning without state-estimation in partially observable Markovian decision processes. *Machine Learning Proceedings 1994* (ICML), 284–292. doi:10.1016/B978-1-55860-335-6.50042-8 *(V0.5'te düzeltildi: yayın yeri ve sayfalar eklendi)*
- Skyrms, B. (2010). *Signals: Evolution, Learning, and Information*. Oxford University Press. doi:10.1093/acprof:oso/9780199580828.001.0001
- Taylor, P. D. (1992). Altruism in viscous populations — an inclusive fitness model. *Evolutionary Ecology* 6: 352–356. doi:10.1007/BF02270971
- Taylor, P. D. & Irwin, A. J. (2000). Overlapping generations can promote altruistic behavior. *Evolution* 54: 1135–1141. doi:10.1111/j.0014-3820.2000.tb00549.x
- Wilson, D. S., Pollock, G. B. & Dugatkin, L. A. (1992). Can altruism evolve in purely viscous populations? *Evolutionary Ecology* 6: 331–341. doi:10.1007/BF02270969
- Zahavi, A. (1975). Mate selection — a selection for a handicap. *J. Theor. Biol.* 53: 205–214. doi:10.1016/0022-5193(75)90111-3
