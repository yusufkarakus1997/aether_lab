# AETHER V0.5 — Matematiksel Temeller: Morphogenesis

V0.1 ([MATEMATIK.md](MATEMATIK.md)), V0.2 ([MATEMATIK_V02.md](MATEMATIK_V02.md)), V0.3
([MATEMATIK_V03.md](MATEMATIK_V03.md)) ve V0.4 ([MATEMATIK_V04.md](MATEMATIK_V04.md))
belgelerinin devamı. V0.5'te canlı 2B dünyadan çıkıp MuJoCo'da 3B bir robota dönüşüyor;
gövde (morfoloji) ve kontrolcü birlikte tasarlanıyor. Her bölümün başında ilgili kod
yazıyor. Deney tasarımı [V0.5_TEKNIK_KARAR.md](V0.5_TEKNIK_KARAR.md)'de, fizik doğrulaması
[V0.5_FIZIK_DOGRULAMA.md](V0.5_FIZIK_DOGRULAMA.md)'de. Bu belge evrim sonucu içermez;
yalnızca fizik doğrulamasının ölçümlerine atıf yapar (§2, §15, §16).

> **Katalog uyarısı.** Motor, dişli, batarya, sensör ve malzeme değerlerinin **hepsi
> varsayımsaldır** (`morpho/catalog.py`). Hiçbiri gerçek bir ürünün veri sayfasından
> alınmadı. Örneklerdeki sayılar "bu modelde" doğrudur; gerçek bir robota aktarılamaz.

> **Görevler M1–M3** ([V0.5_GOREVLER.md](V0.5_GOREVLER.md)): eğimde tork ve çekiş (M1),
> ağırlık merkezi, atalet ve devrilme (M2), Pareto ve baskınlanmayan sıralama (M3). §3,
> §4, §6, §7, §8, §13 ve §14 teoriyi ve **başka düzeneklerle** çözülmüş örnekleri verir;
> görevlerin çözümünü vermez. Önce kâğıtta hesapla.

**Referans robot.** Sayısal örneklerin çoğu "geleneksel" referans gövdeyi kullanır
(`genome.REFERENCE_CONVENTIONAL`, doğrulamada V-ref). Sayılar
`build_robot(encode(...)).summary()` ve `motor.Drive` ile hesaplandı ya da metinde türetildi.

| Gen | Değer | Türetilen | Değer |
|---|---|---|---|
| şasi (uzunluk × genişlik) | 0,60 × 0,40 m | toplam kütle m | 11,19 kg |
| dingil mesafesi L | 0,40 m | tekerlek kütlesi | 4 × 0,848 kg |
| iz genişliği B | 0,52 m | yerden yükseklik | 6 cm |
| tekerlek (çap × genişlik) | 0,20 × 0,06 m | dişli kademesi, verim | 2, η = 0,81 |
| motor, redüksiyon | M2-orta, G = 30 | tekerlek başına en büyük tork | 5,83 N·m |
| batarya | 150 Wh | sabit elektrik yükü | 5,26 W |
| sensör (direk, menzil, açı) | 0,15 m, 4 m, 120° | maliyet (varsayımsal) | 579 € |

1. [Rijit cisim dinamiği](#1-rijit-cisim-dinamiği)
2. [Diferansiyel sürüş kinematiği](#2-diferansiyel-sürüş-kinematiği)
3. [Ağırlık merkezi](#3-ağırlık-merkezi)
4. [Atalet momenti](#4-atalet-momenti)
5. [Newton-Euler denklemleri](#5-newton-euler-denklemleri)
6. [Sürtünme ve çekiş](#6-sürtünme-ve-çekiş)
7. [Devrilme geometrisi](#7-devrilme-geometrisi)
8. [Motor hız-tork ilişkisi](#8-motor-hız-tork-ilişkisi)
9. [Mekanik güç](#9-mekanik-güç)
10. [Enerji verimliliği](#10-enerji-verimliliği)
11. [Genetik morfoloji](#11-genetik-morfoloji)
12. [Beyin ve gövdenin birlikte optimizasyonu](#12-beyin-ve-gövdenin-birlikte-optimizasyonu)
13. [Pareto optimalite](#13-pareto-optimalite)
14. [NSGA-II ve baskınlanmayan sıralama](#14-nsga-ii-ve-baskınlanmayan-sıralama)
15. [Yumuşak temas simülasyonunun sınırları](#15-yumuşak-temas-simülasyonunun-sınırları)
16. [Zaman adımı doğruluğu](#16-zaman-adımı-doğruluğu)
17. [Varsayımlar ve sınırlar](#17-varsayımlar-ve-sınırlar)

[Kaynaklar](#kaynaklar)

---

## 1. Rijit cisim dinamiği

*Kod: `mjcf.robot_xml`, `body.Part`, `validation.Rig`*

### 1.1 Serbestlik derecesi ve hız alanı

Rijit cisimde her iki nokta arasındaki uzaklık sabittir: cisim bükülmez, ezilmez. Bütün
noktaların konumu için bir referans noktasının konumu (3 sayı) ve yönelim (3 sayı) yeter.
Serbest bir rijit cismin **6 serbestlik derecesi** vardır. Yönelim bir dönme matrisiyle
(9 sayı, 6 kısıt), dördeyle (4 sayı, 1 kısıt) ya da Euler açılarıyla (3 sayı, tekillikli)
yazılır. MuJoCo serbest eklemde dördey kullanır: konum için 7, hız için 6 sayı.

AETHER robotu **5 cisimdir**: şasi ve ona menteşeyle bağlı dört tekerlek. Konum koordinatı
nq = 7 + 4 = 11, serbestlik derecesi nv = 6 + 4 = 10. Motor, batarya, elektronik, sensör ve
görev yükü ayrı cisim değildir: şasiye bağlı, kütle taşıyan ama çarpışmayan geometrilerdir.
Şasiye göre kımıldamadıkları için hepsi tek bir rijit cisimdir.

Cismin bir noktası p = c + Rρ (c: kütle merkezi, ρ: cisme yapışık vektör). ρ sabit ve
Ṙ = [ω]× R olduğundan:

```
v_P = v_C + ω × (p − c)
```

Bütün hız alanı iki vektörden gelir: v_C ve ω. `sim.py` tekerlek merkezinin hızını kayma
ölçümü için tam bu formülle hesaplar.

**Sayılarla.** Referans robot yerinde dönüyor, ω_z = 3,80 rad/s (MuJoCo'da ölçülen, §2.4).
Sol ön tekerlek merkezi (0,20; 0,26) m'de; hızı ω × r = (−ω_z y, ω_z x) = (−0,99; 0,76)
m/s. **Yanal bileşen 0,76 m/s.** Tekerlek yana yuvarlanamaz; bu hız ancak kayarak oluşur.
Kızaklı sürüşün bütün zorluğu bu bir satırda (§2.3).

### 1.2 Genelleştirilmiş hareket denklemi

MuJoCo bütün sistemi tek denklemle yazar:

```
M(q) v̇ + c(q, v) = τ + J_cᵀ f
```

M(q) 10 × 10 kütle matrisidir (simetrik, pozitif tanımlı; kinetik enerji T = ½ vᵀMv).
c(q, v) yerçekimi, Coriolis ve merkezkaç terimleri; τ motor torku, yatak sönümü ve eklem
sürtünmesi; f temas kuvvetleri, kısıt çözücü bulur (§15). Bu biçimi verimli hesaplayan
algoritmalar Featherstone (2008)'de. §5'teki Newton-Euler denklemleri bu denklemin tek
cisimlik halidir.

10 serbestliğin yalnızca 4'ü doğrudan sürülür. Şasinin 6 serbestliği **yalnızca temas
kuvvetleriyle** değişir: ilerlemek, dönmek, yokuş çıkmak, hepsi sürtünmeden geçer.

**Neden önemli?** Kütle ve atalet her bileşen için ayrı verilir; MuJoCo cismin toplam
ataletini geometrilerden kendisi hesaplar. `body.py` aynısını bağımsız Python koduyla
yapar, test ikisini karşılaştırır. İki bağımsız yol aynı sonucu vermiyorsa bir hata var.

## 2. Diferansiyel sürüş kinematiği

*Kod: `control.ClassicController`, `validation.kinematic_radius`, `skid_steady_state`, `skid_dynamic`, `check_turn`*

### 2.1 İki tekerlekli ideal model

Tekerlekler y = ±B/2'de, yarıçap r. Kaymadan yuvarlanmada tekerlek merkezinin ileri hızı
rω'dır. §1.1'deki hız alanını iki tekerleğe yazalım (v: ileri hız, ω_z: sapma hızı):

```
v − ω_z B/2 = r ω_sol          v + ω_z B/2 = r ω_sağ

v   = r (ω_sağ + ω_sol) / 2
ω_z = r (ω_sağ − ω_sol) / B
R   = v / ω_z = (B/2) (ω_sağ + ω_sol) / (ω_sağ − ω_sol)
```

ω_sağ = ω_sol ise düz gider (R = ∞); ω_sağ = −ω_sol ise yerinde döner (R = 0); ω_sağ = 0
ise sağ tekerlek etrafında döner (R = B/2). Dönme merkezi gövdenin y ekseni üzerindedir ve
**anlık dönme merkezi (ICR)** adını alır. İdeal robot yana kayamaz: ẋ sin ψ − ẏ cos ψ = 0
(ψ: yön açısı). Bu **holonomik olmayan** bir kısıttır: hızları sınırlar ama bir konum
kısıtına integre edilemez. Robot her (x, y, ψ)'ye yine ulaşır; yalnızca manevra gerekir.

**AETHER'de.** Kontrolcü u_sol, u_sağ ∈ [−1, 1] verir. Klasik kontrolcü
`u_sol = ileri − dönüş`, `u_sağ = ileri + dönüş` yazar; pozitif dönüş sola çevirir.
`kinematic_radius` ω yerine u kullanır, yani tekerlek hızını u ile orantılı varsayar
(yaklaşık doğru, §8.2). Referansta B = 0,52 m: u_sağ/u_sol = 0,5 → R_kin = 0,26·1,5/0,5 =
0,78 m; u_sağ = 0 → R_kin = 0,26 m.

### 2.2 Dört tekerlek: kayma zorunlu

AETHER robotunun tekerlekleri (±L/2, ±B/2)'de; bir tarafın iki tekerleği aynı u'yu alır.
Gövde ω_z ile dönerken i. tekerleğin temasındaki yanal hız v_y + ω_z·x_i'dir. Ön tekerlekte
x = +L/2, arkada −L/2: ω_z ≠ 0 iken ikisi birden sıfır olamaz. **Dönüşte en az bir aks yana
kayar.** Yanal kayma μN'lik sürtünme doğurur ve dönmeye karşı bir moment oluşturur. Robotun
dönebilmesi için tekerleklerin ileri yönde de kayması gerekir: dış taraf yerden hızlı, iç
taraf yerden yavaş döner. Kayan her temas enerji harcar.

**Kaba bir sezgi.** Yerinde dönüşte bütün tekerlekler tamamen yana kaysaydı direnç momenti
≈ Σ μN_i|x_i| = μmgL/2 olurdu. Döndüren moment boyuna kuvvetlerden gelir ve kolu B/2'dir.
İkisi aynı sürtünme bütçesini paylaşır (§6.1). Sonuç: **L/B büyüdükçe dönmek zorlaşır.**
Referansta L/B = 0,77. Paletli araçlar için aynı çerçeve Wong (2008)'de işlenir.

### 2.3 ICR genişlemesi

Kayma varken her tarafın kendi ICR'si vardır: sol taraf y_sol'da, sağ taraf y_sağ'da.
"Tekerleğin çevre hızı, gövdenin o noktadaki hızına eşit" koşulunu iki tarafa yazalım:

```
v − ω_z y_sol = r ω_sol,    v − ω_z y_sağ = r ω_sağ    ⇒    ω_z = r (ω_sağ − ω_sol) / (y_sol − y_sağ)
χ = (y_sol − y_sağ) / B ≥ 1:    v = r (ω_sağ + ω_sol) / 2,    ω_z = r (ω_sağ − ω_sol) / (χB),    R = χ R_kin
```

İdealde χ = 1. Kayan robot, iz genişliği χB olan ideal bir robot gibi döner (simetrik kayma
varsayımı). Mandow ve ark. (2007) tekerlekli kızaklı bir robotta (Pioneer P3-AT) farklı
lastik ve zeminlerde ICR'leri deneysel olarak belirleyip böyle bir kinematik model kurar; χ
zemine, yüke ve hıza bağlıdır. Kozłowski ve Pazderski (2004) kızaklı robotu kinematik,
dinamik ve tahrik düzeylerinden oluşan bir sistem olarak modeller.

### 2.4 AETHER'de bulunan sayılar

Doğrulama (kontrol 3) ideal kinematiği, MuJoCo'dan bağımsız bir Coulomb kızaklı sürüş
modelini (yarı-statik ve zaman alanı, aynı sonuç) ve MuJoCo'yu karşılaştırdı. Referans
robot, μ = 0,8:

| Manevra (u_sol / u_sağ) | R_kin | Coulomb modeli | MuJoCo | χ = MuJoCo / R_kin |
|---|---|---|---|---|
| 1 / 0,5 (yay) | 0,78 m | 2,57 m | 4,36 m | 5,6 |
| 1 / 0 (bir taraf duruyor) | 0,26 m | 0,375 m | 0,53 m | 2,0 |
| 1 / −1 (yerinde), sapma hızı | — | −5,23 rad/s | −3,80 rad/s | — |

Yerinde dönüşte R_kin = 0; oran sapma hızından okunur. Coulomb modelinde tekerlekler
≈ ±21,9 rad/s döner; ideal kinematik r·Δω/B = 0,1·43,8/0,52 ≈ 8,4 rad/s derdi, model 5,23
buluyor: modelin kendisinde bile χ ≈ 1,6. MuJoCo daha da yavaş döner (§15).

**Neden önemli?** Koridor dünyası (D) bol dönüş içerir. Dönüşün süresi ve enerjisi, L/B
seçimi ve dönüşle ilgili tasarım sıralamaları **modele bağlıdır**. Rastgele 16 gövdede
sim/model oranı 0,86 ± 0,21 (aralık 0,29–1,06); fark gövdeden gövdeye değiştiği için
sıralamayı da etkileyebilir.

## 3. Ağırlık merkezi

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `body.composite`, `Robot.com_height`, `Robot.axle_loads`, `Robot.wheel_static_loads`*

### 3.1 Tanım ve türetme

Düzgün yerçekiminde ağırlık merkezi ile kütle merkezi aynı noktadır; kod kısaca **KM** der.
Ayrık parçalar için m = Σ mᵢ ve c = Σ mᵢcᵢ/m (sürekli cisimde c = (1/m)∫p dm). **Neden bu
formül?** Yerçekiminin herhangi bir O noktasına göre toplam momenti, c'ye konmuş tek bir mg
kuvvetinin momentine eşit olmalı:

```
Σ (cᵢ − O) × mᵢ g = (c − O) × m g   her O için   ⇔   (Σ mᵢ cᵢ − m c) × g = 0   ⇔   c = Σ mᵢ cᵢ / m
```

Üç kullanışlı özellik:

1. **Gruplama serbest.** Önce alt montajların KM'sini bul, sonra onları tek parça gibi
   birleştir; sonuç aynı.
2. **Simetri.** Kütle bir düzleme göre simetrikse KM o düzlemdedir. AETHER robotu sol-sağ
   simetrik olduğundan c_y = 0.
3. **Kaydırma kısayolu.** Toplam m'li sistemde mₐ kütleli bir parça Δx kayarsa KM mₐΔx/m
   kayar. 11,2 kg'lık robotta 1,2 kg'lık batarya 10 cm öne gidince KM ≈ 1,1 cm öne gider.

**AETHER'in koordinatları.** Şasi çerçevesinde orijin şasinin geometrik merkezi; x ileri,
y sol, z yukarı. **Aks şasinin dikey ortasından geçer**, yani orijin aks yüksekliğindedir;
düz zeminde KM'nin yerden yüksekliği h = r + c_z. Her parçanın kendi KM'si geometrik
merkezidir (homojen kutu ve silindir).

### 3.2 İki bileşenli örnek

Bir deney arabası (AETHER robotu değil); koordinatlar dingillerin ortasındaki yer
noktasından, (x; z) olarak. Gövde 8 kg, KM (0; 0,12) m; direk tepesindeki sensör 2 kg,
(0,10; 0,60) m.

```
c_x = (8·0 + 2·0,10) / 10 = 0,020 m         c_z = (8·0,12 + 2·0,60) / 10 = 0,216 m
Kısayolla: Δc_z = 2·(0,60 − 0,12)/10 = 0,096 m   →   0,12 + 0,096 = 0,216 ✓
```

Kütlenin %20'si KM'yi 9,6 cm yukarı çekti. Yüksekteki küçük kütleler pahalıdır (§7.3).

### 3.3 Statik aks yükleri

Düz zeminde, durağan araç. Arka aksın temas çizgisine göre moment dengesi (orijin
dingillerin ortasında): N_ön·L = W(L/2 + c_x), yani **N_ön = W(L/2 + c_x)/L** ve
N_arka = W − N_ön. `axle_loads` tam bunu yazar; sol-sağ paylaşım aynı mantıkla
(B/2 ± c_y)/B. Deney arabasında L = 0,40 m, W = 98,1 N: N_ön = 98,1·0,22/0,40 = 53,96 N,
N_arka = 44,15 N. Doğrulama (kontrol 8b) bu formülü MuJoCo'nun temas kuvvetleriyle
karşılaştırdı: ΣN = mg ve ön aks payı %3 içinde.

**Neden önemli?** KM devrilme açısını (§7), tekerlek yüklerini ve dolayısıyla çekişi (§6) ve
yuvarlanma direncini belirler. Evrimin KM üzerindeki kolları konum genleridir:
`battery_x`, `electronics_x`, `sensor_x`, `sensor_height` (§11).

## 4. Atalet momenti

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `body.box_inertia`, `body.cyl_inertia`, `body.composite`; test `tests/test_morpho_body.py`*

### 4.1 Atalet tensörü

Kütle öteleme ivmesine, atalet dönme ivmesine direnci ölçer. KM'ye göre konum ρ ise:

```
I = ∫ ( (ρ·ρ) E − ρ ρᵀ ) dm

I_xx = ∫ (y² + z²) dm     I_yy = ∫ (x² + z²) dm     I_zz = ∫ (x² + y²) dm
I_xy = −∫ x y dm          I_xz = −∫ x z dm          I_yz = −∫ y z dm
```

Açısal momentum H = Iω, dönme kinetik enerjisi T = ½ωᵀIω, n ekseni etrafındaki skaler
atalet I_n = nᵀIn. Köşegen dışı terimler **çarpım ataletidir**.

### 4.2 Kutu ve silindir

**Kutu** (a × b × h, kütle m, homojen; yoğunluk m/(abh)) ve **silindir** (yarıçap r, boy h,
ekseni z; ince halka dm = (2m/r²)ρ dρ):

```
kutu:      ∫ x² dm = (m/(abh)) · bh · ∫_{−a/2}^{a/2} x² dx = m a²/12
           I = (m/12) · diag( b² + h²,  a² + h²,  a² + b² )
silindir:  I_zz = ∫₀^r ρ² (2m/r²) ρ dρ = m r²/2                          (eksen etrafında)
           I_xx = ∫ y² dm + ∫ z² dm = m r²/4 + m h²/12 = m (3r² + h²)/12   (çap etrafında)
```

(∫y² dm = ½∫ρ² dm, çünkü x ve y simetrik.) Kod tam bu formülleri kullanır; silindirin ekseni
motor ve tekerlekte y, direkte z'dir. **Referans tekerlek:** r = 0,10 m, genişlik 0,06 m,
etkin yoğunluk 450 kg/m³ → m = 450·π·0,1²·0,06 = 0,848 kg. Aks etrafında
½·0,848·0,01 = 0,00424 kg·m²; çap etrafında 0,848·(0,03 + 0,0036)/12 = 0,00238 kg·m².

### 4.3 Paralel eksen teoremi

Atalet, hangi noktaya göre alındığına bağlıdır. O'ya göre konum ρ_O = d + ρ_C olsun (d:
O'dan KM'ye). KM'nin tanımı gereği ∫ρ_C dm = 0, çapraz terimler düşer:

```
I_O = I_C + m ( (d·d) E − d dᵀ )          skaler: I_O = I_C + m d⊥²
```

d⊥ eksene dik uzaklıktır. Teorem **KM'den** başka bir noktaya geçer; iki keyfi nokta
arasında önce KM'ye dönülür. Paralel eksenler arasında en küçük atalet KM'den geçendir.

**Sayılarla.** Bir tekerleğin şasi merkezinden geçen düşey eksen etrafındaki ataleti:
d = (0,20; 0,26) m, d⊥² = 0,1076 m². Kendi terimi 0,00238, kaydırma terimi
0,848·0,1076 = 0,0913 kg·m², 38 kat. Uzaktaki kütlenin şekli neredeyse önemsizdir; konumu
belirleyicidir.

### 4.4 Bileşik atalet

`body.composite` önce m ve c'yi bulur, sonra her parçanın kendi KM'sine göre tensörünü Iᵢ
paralel eksenle ortak KM'ye taşıyıp toplar:

```
I = Σ [ Iᵢ + mᵢ ( (dᵢ·dᵢ) E − dᵢ dᵢᵀ ) ],     dᵢ = cᵢ − c
```

Parça döndürülmüş olsaydı Iᵢ yerine R Iᵢ Rᵀ gelirdi; bizde bütün parçalar eksenlere hizalı,
Iᵢ köşegen. Referans robotun KM'ye göre tensörü (kg·m²):

```
      [  0,356    0       −0,0132 ]
I  =  [  0        0,397    0      ]
      [ −0,0132   0        0,700  ]
```

- **I_zz = 0,700** (sapma). 0,375'i (%53,5) dört tekerlekten; tekerleklerin kendi eksen
  terimleri yalnızca 0,0095, gerisi paralel eksen kaydırması. Ortadaki 1 kg'lık görev yükü
  0,0038 katıyor; aynı 1 kg bir tekerleğin yerinde olsaydı ≈ 0,108 katardı.
- **I_xy = I_yz = 0**: sol-sağ simetri. **I_xz ≠ 0**: kütle x–z düzleminde simetrik değil
  (sensör önde ve yukarıda, elektronik arkada ve aşağıda).
- **Asal eksenler.** Özdeğerler (0,356; 0,397; 0,701). x ve z asal eksenleri y etrafında
  ≈ 2,2° dönmüş: tan 2φ = 2I_xz/(I_xx − I_zz) = −0,0265/−0,344.

**Neden önemli?** I_zz dönüşte sapma ivmesini sınırlar (§2, §5). I_xx ve I_yy yuvarlanma ve
yunuslamayı, dolayısıyla tümsekte devrilmeyi etkiler. Tekerleğin aks ataleti ve motorun
yansıtılmış ataleti etkin kütleye girer (§5.3, §8.6). Kütle, KM ve atalet **gen değildir**;
bileşenlerden türetilir (§11.2).

## 5. Newton-Euler denklemleri

*Kod: `validation.skid_dynamic`, `validation.longitudinal_ode`*

### 5.1 Öteleme ve dönme

```
Σ F_dış = m a_C                         (öteleme)
M_C = I ω̇ + ω × (I ω)                   (dönme; cisim çerçevesinde, KM'ye göre)
```

İç kuvvetler (cıvatalar, dişliler) çift çift birbirini götürür; KM'yi yalnızca yerçekimi ve
temas kuvvetleri hızlandırır. Dönme denklemi M_C = dH/dt'den gelir. Eylemsiz çerçevede I
cisimle birlikte döner ve değişir; cisim çerçevesinde sabittir. Dönen çerçevede bir vektörün
türevi "çerçeve içindeki türev + ω × vektör" olduğundan ω × (Iω) terimi çıkar. Asal eksenlerde
(Euler denklemleri) I₁ω̇₁ − (I₂ − I₃)ω₂ω₃ = M₁ ve döngüsel benzerleri. ω × (Iω) **jiroskopik
terimdir**: açısal ivme sıfırken bile moment gerekebilir.

**Örnek: sapma, yunuslama momenti ister.** Referans robot yerinde dönüyor, ω = (0, 0, ω_z).
§4.4'teki I ile Iω = (I_xz ω_z, 0, I_zz ω_z) ve ω × (Iω) = (0, I_xz ω_z², 0). Sabit hızla
dönmek bile y ekseni etrafında I_xz ω_z² moment ister: ω_z = 3,80 rad/s'de
0,0132·14,4 = **0,19 N·m**. Temas kuvvetleri bunu ön-arka aks arasında ≈ 0,19/0,40 ≈ 0,48 N'lik
bir yük farkıyla sağlar. 110 N'lik ağırlık yanında önemsiz, ama ω² ve asimetriyle büyür.

### 5.2 Düzlemsel hareket ve tekerlek denklemi

Doğrulamanın bağımsız dönüş modeli (`skid_dynamic`) gövdeyi düzlemsel alır. Cisim
çerçevesinde v = (v_x, v_y), ivme a = v̇ + ω × v. Her tekerlek için ayrıca
(`longitudinal_ode`) bir dönme denklemi yazılır:

```
m (v̇_x − ω_z v_y) = Σ F_x        m (v̇_y + ω_z v_x) = Σ F_y        I_z ω̇_z = Σ (x F_y − y F_x)
J ω̇ᵢ = τᵢ − r Fᵢ − b ωᵢ − fᵢ sgn ωᵢ
```

Kararlı dönüşte (v̇ = 0, v_y ≈ 0) ΣF_y = mω_z v_x: **merkezcil kuvvet**, tekerleklerin yanal
sürtünmesinden gelir. Tekerlek denkleminde J tekerlek ataleti + motorun yansıtılmış ataleti
(§8.6), Fᵢ yerin tekerleğe ileri itişi, b yatak sönümü, fᵢ Coulomb dirençleri (motor iç
sürtünmesi + yuvarlanma).

### 5.3 Etkin kütle

Kaymasız yuvarlanmada v = rω. Fᵢ'yi tekerlek denkleminden çekip m v̇ = ΣFᵢ − F_dir'e koyalım:

```
(m + 4J/r²) v̇ = 4τ/r − …          ⇒          M_eff = m + 4 (J_t + G² J_m) / r²
referans:  M_eff = 11,19 + 4·(0,00424 + 0,0108)/0,01 = 11,19 + 6,02 = 17,21 kg      (+%54)
```

Robot ivmelenirken 11,2 değil 17,2 kg'lıkmış gibi davranır; fazlanın ≈ %72'si 30 kat hızlı
dönen motor rotorlarından gelir. Akım sınırının altında τ = gain·u + bias·ω (§8.2) ve araç
birinci dereceden bir sistemdir; zaman sabiti T = M_eff r²/(4(b − bias)) =
17,21·0,01/(4·0,330) = 0,130 s.

**Neden önemli?** Doğrulamanın ivmelenme kontrolü (2) MuJoCo'yu tam bu ODE ile karşılaştırır
(çekiş sınırı ve yük aktarımı eklenmiş haliyle, §6.4). V-ref ve V-small %2,7 içinde geçti.

## 6. Sürtünme ve çekiş

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `mjcf.world_xml` (μ), `catalog.ROLLING_RESISTANCE_LEN`, `body.Robot.max_slope_torque`, `validation.check_slip`, `check_friction_law`, `longitudinal_ode`, `sim.Episode._metrics`*

### 6.1 Coulomb yasası ve sürtünme konisi

```
yapışma:   ‖F_t‖ ≤ μ N            kayma:   F_t = −μ N · s / ‖s‖      (s: kayma hızı)
```

İzin verilen temas kuvvetleri {(N, F_t) : ‖F_t‖ ≤ μN} 3B'de bir **konidir**. MuJoCo'da
`cone="elliptic"` bu koniyi tam kullanır; piramit seçeneği onu düzlemlerle yaklaşıklar.
Önemli sonuç: **sürtünme bütçesi paylaşılır**, F_x² + F_y² ≤ (μN)². Dönüşte yanal kaymaya
giden sürtünme ileri itişten eksilir (§2.2). MuJoCo'da statik ve kinetik sürtünme ayrımı
yoktur; tek μ vardır. Eşit öncelikte iki geometrinin sürtünmesinden büyüğü alınır; tekerlekte
0 yazdığı için temasın μ'sü zeminin μ'südür. Parkurlarda μ 0,6–1,0 arasında rastgele seçilir.

**Kayma başlangıcı.** Eğimde kilitli gövdede N = mg cos θ, tutmak için gereken sürtünme
mg sin θ; koşul tan θ_kayma = μ. μ = 0,8 → 38,66°; MuJoCo (kontrol 6) 38,58°. **Durma
mesafesi.** Kayan gövdede yavaşlama μg sabit, s = v₀²/(2μg): v₀ = 2 m/s, μ = 0,8 →
0,2548 m; MuJoCo (3c) 0,2558 m.

### 6.2 Yuvarlanma direnci

Lastik ezilir; normal kuvvetin bileşkesi aksın μ_r kadar önüne kayar ve τ_rr = μ_r N direnç
torku doğar. Eşdeğer kuvvet F_rr = τ_rr/r = (μ_r/r)N = C_rr N. Katalogda μ_r = 1,5 mm
(varsayımsal). Referans tekerlekte C_rr = 0,0015/0,1 = 0,015; bütün robot için
F_rr = 0,015·109,8 = 1,65 N. **Büyük tekerlek daha az yuvarlanma direnci demektir**; bedeli
kütle ve ataletir. Kod direnci tekerlek ekleminde Coulomb sürtünmesi olarak, **statik**
tekerlek yükü × cos θ ile uygular; ivmedeki yük aktarımını izlemez (neden böyle seçildiği
doğrulama C1'de).

### 6.3 Çekiş sınırı

Tekerleğin yere aktarabildiği itiş sürtünmeyle sınırlıdır: Fᵢ = τᵢ/r (eksi tekerleği
hızlandırmaya giden pay) ≤ μNᵢ. Tork bunu aşarsa tekerlek **patinaj** yapar; fazla tork
tekerleği hızlandırır ve ısıya gider. Kod kaymayı s = |ωr − v_x| / max(|ωr|, |v_x|, 0,05)
ile ölçer.

Dört tekerlekten çekişte (4×4) düz zeminde ΣN = mg olduğundan en büyük ivme μg'dir; yük
dağılımı ne olursa olsun, **yeter ki** her tekerlek kendi μNᵢ payını kullanabilsin. AETHER'de
aynı taraftaki ön ve arka tekerlek aynı torku alır; az yüklü tekerlek önce kayar. Doğrulamadan
örnek: V-farm'da (60:1) tekerlek başına durma torku 328 N itiş verebiliyor, çekiş sınırı μ = 0,8'de 96 N.
Kalkış patinajla geçer (kontrol 2, §15).

### 6.4 İvmede yük aktarımı

İvmelenen araçta KM'ye etkiyen eylemsizlik "kuvveti" −ma, KM yüksekliği h'de etkir. Moment
dengesi yükü arkaya aktarır (l_ön, l_arka: KM'nin ön ve arka aksa yatay uzaklığı):

```
ΔN = m a h / L          N_ön = W l_arka / L − ΔN          N_arka = W l_ön / L + ΔN
```

AETHER'in ODE'si aynı ilişkiyi kullanır: N_ön = [mg cos θ (L/2 + c_x) − h·ΣF]/L.

**Örnek: taşıma arabası** (AETHER robotu değil). m = 20 kg, L = 0,50 m, KM ortada
(l_ön = l_arka = 0,25 m), h = 0,20 m, μ = 0,7. a = 2 m/s²'de ΔN = 20·2·0,20/0,50 = 16 N:
N_arka = 114,1 N, N_ön = 82,1 N. Arkadan çekişte ma ≤ μN_arka ve N_arka ivmeyle artar;
önden çekişte tersi:

```
arka çekiş:  a ≤ μ g (l_ön/L) / (1 − μ h/L) = 4,77 m/s²
ön çekiş:    a ≤ μ g (l_arka/L) / (1 + μ h/L) = 2,68 m/s²          4×4:  a ≤ μ g = 6,87 m/s²
```

Yük aktarımı arka çekişe yardım eder, ön çekişe zarar verir.

### 6.5 Eğimde kuvvetler

θ eğimli yokuşu yukarı çıkan araç için eğim boyunca ve eğime dik:

```
Σ F_itiş = m g sin θ + C_rr m g cos θ + m a          Σ N = m g cos θ
N_arka = m g (l_ön cos θ + h sin θ) / L               N_ön = m g (l_arka cos θ − h sin θ) / L
```

Kaymasız ve 4×4'te en büyük itiş μ m g cos θ; sabit hızda koşul
sin θ + C_rr cos θ ≤ μ cos θ. Yokuşa bakan araçta yük arkaya kayar (ikinci satır, ön temas
çizgisine göre moment dengesi). N_ön'ün sıfıra indiği açı tan θ = l_arka/h, yani arkaya
devrilme açısıdır (§7.2): yük aktarımı ve devrilme aynı moment dengesinin iki yüzüdür.

**Örnek: aynı taşıma arabası**, θ = 15°, C_rr = 0,02, r = 0,125 m:

```
gereken itiş          : 196,2 · (0,2588 + 0,02·0,9659) = 54,6 N
toplam tekerlek torku : 54,6 · 0,125 = 6,82 N·m   (dört tekerleğe eşit: 1,71 N·m)
çekiş sınırı (4×4)    : 0,7 · 196,2 · 0,9659 = 132,7 N        tekerlek yükleri: N_arka = 115,1 N, N_ön = 74,4 N
4×4'te en büyük eğim  : 34,2°
```

Tekerlek torku motor torkuna τ_m = τ_w/(ηG) ile çevrilir (§8.4). Duruşta motor iç sürtünmesi
ve yuvarlanma direnci statik sürtünme gibi davranır; bu "ölü bant" hesaba ayrıca girer
(doğrulama A.2). `Robot.max_slope_torque` yalnızca **tork** dengesini çözer:
4τ_max/r = mg(sin θ + C_rr cos θ). a sin θ + b cos θ biçimindeki denklemler
√(a² + b²)·sin(θ + φ) özdeşliğiyle çözülür. Sonuç bir üst sınırdır: çekişi, batarya akım
sınırını (§8.7) ve motor iç sürtünmesini içermez.

**Neden önemli?** C dünyası 10°, 20° ve 30° eğim içerir; doğrulamanın eğim kontrolü (4)
gereken torku %0,6 içinde tuttu. Eğimde başarısızlığın iki ayrı nedeni vardır: motor yetmez
(tork) ya da tekerlek kayar (çekiş). Çözümleri de farklıdır: birincisinde dişli ya da motor,
ikincisinde yük dağılımı ya da yüzey.

## 7. Devrilme geometrisi

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `body.Robot.static_tip_angles`, `validation.check_tipping`, `sim.SimSettings.tip_deg`*

### 7.1 Destek çokgeni

Durağan bir cisim, KM'den geçen yerçekimi doğrusu **destek çokgeninin** içine düştüğü sürece
devrilmez. Destek çokgeni temas noktalarının dışbükey zarfıdır. AETHER robotunda bir
dikdörtgen: ön ve arkada aks altı temas çizgileri (x = ±L/2), yanlarda tekerleğin **dış** alt
kenarı (y = ±(B/2 + w/2)). Gövde yana yattıkça silindirik tekerlek dış kenarına basar.

### 7.2 Eğik düzlemde devrilme açısı

Gövde θ eğimli düzleme paralel duruyor. Gövde çerçevesinde KM, devrilme kenarına yatay d,
düzleme dik h uzaklıkta. Yerçekiminin bileşenleri: eğim boyunca g sin θ, düzleme dik g cos θ.
Kenara göre moment:

```
devirici:  m g sin θ · h          geri getirici:  m g cos θ · d
Devrilme:  sin θ · h > cos θ · d     ⇔     tan θ_dev = d / h
```

Dört yönün her biri için d, KM'nin ilgili kenara yatay uzaklığıdır; h düzlemden KM'ye
yüksekliktir (düz zeminde r + c_z). KM bir kenara yaklaştıkça o yöndeki açı küçülür, karşı
yöndeki büyür.

### 7.3 İki bileşenli örnek

§3.2'deki deney arabası. Destek x = ±0,20 m, y = ±0,22 m; c_x = 0,020 m, h = 0,216 m.

| Yön | d | tan θ = d/h | θ_dev |
|---|---|---|---|
| Öne (burun aşağı) | 0,20 − 0,02 = 0,18 m | 0,833 | 39,8° |
| Arkaya | 0,20 + 0,02 = 0,22 m | 1,019 | 45,5° |
| Yana | 0,22 m | 1,019 | 45,5° |

Sensörsüz gövde (h = 0,12 m, c_x = 0) öne 59,0°, yana 61,4°'de devrilir. Direği 0,30 m'ye
indirince h = 0,156 m ve öne devrilme 49,1° olur. Kütlenin %20'si 5 kat yükseğe konunca öne
devrilme payı ≈ 19° azaldı.

### 7.4 Kayma mı, devrilme mi? Sınırlar

Tekerlekler kilitliyse iki sınır yarışır: tan θ = μ'de kayar, tan θ = d/h'de devrilir;
**hangisi küçükse o önce olur.** Deney arabasında öne doğru μ = 0,8 ise kayma 38,7°,
devrilme 39,8°: araç kıl payı önce kayar. Alçak ve geniş robotlarda devrilme çoğu zaman
kaymanın arkasında saklı kalır; doğrulamada alçak bir gövde μ = 1,5'te devrilmeden önce kaydı,
devrilmeyi ölçmek için μ = 4 kullanıldı (doğrulama C6).

**Şasi taşması: formül bir alt sınırdır.** Formül yalnızca tekerlek desteğini sayar. Şasi
aksın ötesine taşıyorsa gövde öne yattıkça burun yere değebilir; burun yeni bir temas noktası
olur ve destek çokgeni büyür. Gerçek devrilme açısı formülden **büyük** olur. Doğrulamada
V-short (kısa dingil, taşan şasi): formül 31,1°, MuJoCo 37,8° (doğrulama C5).

**Dinamik not.** Statik formül tümsekleri, darbeleri ve ivmeyi bilmez. Yarı-statik bir
genişletme: dönüşte yanal ivme a_y = v·ω_z ve düz zeminde yana devrilme koşulu a_y/g > d/h.
Deney arabasında d/h = 1,02, yani ≈ 1 g gerekir; ama yanal kuvvet sürtünmeyle sınırlıdır
(a_y ≤ μg), μ < d/h ise araç devrilmeden önce yana kayar. Eğim, dönüş ve tümsek birleşince
pay hızla erir. Simülasyon gövde ekseni ile zemin normali arasındaki açı 70°'yi geçince bölümü
"devrildi" diye bitirir.

**Neden önemli?** Devrilme bölümü başarısızlıkla bitirir (f1 ve f2 cezası). Evrim KM'yi konum
genleri ve direk yüksekliğiyle, destek çokgenini dingil mesafesi, iz ve tekerlek genişliğiyle
değiştirir. Yüksek direk daha iyi görüş verebilir ama devrilme payını yer.

## 8. Motor hız-tork ilişkisi

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `catalog.Motor`, `catalog.gear_stages`, `motor.Drive`, `mjcf.robot_xml` (gainprm, biasprm, frictionloss, armature), `body.Robot.wheel_torque_max`*

### 8.1 Fırçalı DC motorun üç denklemi

```
e   = k ω_m          zıt EMK (ω_m: motor mili açısal hızı)
V_t = i R + e        uç gerilimi (sargı endüktansı ihmal: akım anında oturur)
τ_m = k i            motor torku
```

**Neden aynı k?** Zıt EMK'ye karşı harcanan elektrik gücü e·i, mile verilen mekanik güç
τ_m·ω_m'ye eşittir: k_e ω_m i = k_t i ω_m ⇒ k_t = k_e (SI'da N·m/A = V·s/rad). Sabit V'de
kararlı durumda i = (V − kω_m)/R; torka koyunca bir doğru çıkar:

```
τ_m(ω_m) = k V/R − (k²/R) ω_m
stall torku τ_s = k V/R  (ω_m = 0)      boşta hız ω_0 = V/k  (τ_m = 0)      stall akımı I_s = V/R
```

**M2-orta, V = 24 V** (R = 2 Ω, k = 0,030): ω_0 = 800 rad/s (7 639 dev/dk), τ_s = 0,36 N·m,
I_s = 12 A.

Katalog (bütün değerler **varsayımsal**) τ_s ve ω_0'ı ayrı vermez; ikisini de aynı (V, R, k)'den
türetir. Böylece "hem çok güçlü hem çok hızlı hem hafif" gibi fiziksel olarak imkânsız bir
motor yazılamaz. "Ulaşılabilir P" sürücü akım sınırı altındaki en büyük mil gücüdür (§9.2),
η_maks iç sürtünmeyle en büyük motor verimi (§8.6).

| Motor | R (Ω) | k | I0 (A) | I_peak | I_cont | ω_0 (rad/s) | τ_s (N·m) | V²/4R (W) | ulaşılabilir P (W) | η_maks |
|---|---|---|---|---|---|---|---|---|---|---|
| M1-küçük | 8,0 | 0,022 | 0,08 | 3 | 0,8 | 1 091 | 0,066 | 18 | 18 | 0,70 |
| M2-orta | 2,0 | 0,030 | 0,20 | 8 | 2,5 | 800 | 0,36 | 72 | 72 | 0,76 |
| M3-büyük | 0,8 | 0,045 | 0,40 | 15 | 5 | 533 | 1,35 | 180 | 180 | 0,78 |
| M4-güçlü | 0,3 | 0,060 | 0,80 | 25 | 10 | 400 | 4,80 | 480 | 412,5 | 0,81 |
| M5-verimli | 0,5 | 0,050 | 0,15 | 18 | 7 | 480 | 2,40 | 288 | 270 | 0,89 |

### 8.2 PWM ve afin aktüatör

Sürücü bara gerilimini görev oranı u ∈ [−1, 1] ile açıp kapar; ortalama gerilim uV. Dişliden
sonra tekerlek torku (ω: tekerlek açısal hızı, G: redüksiyon, η: dişli verimi):

```
τ_w = η G k i = η G k (u V − k G ω) / R = gain · u + bias · ω
gain = η G k V / R          bias = −η G² k² / R
```

Referans (M2, G = 30, η = 0,81): gain = 8,748 N·m, bias = −0,328 N·m·s/rad. bias hızla
orantılı bir frendir: zıt EMK motoru **elektriksel bir sönüm** gibi davrandırır. MuJoCo'da bu
bir `general` aktüatördür (`gainprm` = gain, `biastype="affine"`, `biasprm="0 0 bias"`);
`implicitfast` tümleyici bu hız terimini örtük çözer (§16.1). Kararlı durumda
ω = (gain·u − dirençler)/(b − bias); dirençler sabit olduğu için tekerlek hızı u ile tam
orantılı değil, afindir (§2.1'deki yaklaşımın sınırı).

### 8.3 Akım sınırı ve köşe hızı

Sürücü akımı ±I_peak'te keser; tekerlek torku |τ_w| ≤ ηGk·min(I_peak, I_s). Referansta
0,81·30·0,03·8 = 5,832 N·m. u = 1'de tork doğrusunun bu sınırı kestiği **köşe hızı**
gain − |bias|ω_c = τ_maks'tan ω_c = (8,748 − 5,832)/0,328 = 8,89 rad/s, yani 0,89 m/s. Bunun
altında motor **sabit torkta** (akım sınırında), üstünde zıt EMK doğrusunda çalışır. Kalkış
bu yüzden akım sınırında geçer.

### 8.4 Dişli kutusu

```
ω_m = G ω          τ_w = η G τ_m          P_w = τ_w ω = η τ_m ω_m = η P_m
kademe sayısı  n = max(1, ⌈ln G / ln 7⌉)          η = 0,90ⁿ
```

Dişli hızı G kat düşürür, torku ηG kat artırır, gücün (1 − η)'sını ısıya çevirir. Tekerlek
torkundan motor torkuna τ_m = τ_w/(ηG). Katalogda kademe başına en büyük oran 7, verim 0,90:
G ≤ 7 bir kademe (η = 0,90), 7 < G ≤ 49 iki (0,81), 49 < G ≤ 80 üç kademe (0,729). Her kademe
0,30·m_motor + 0,02 kg ekler (varsayımsal). Referans G = 30: iki kademe, motor + dişli
0,392 kg; tekerlek tarafında ω_0 = 800/30 = 26,7 rad/s (2,67 m/s) ve stall torku
ηGτ_s = 8,748 N·m. **G büyüdükçe tork artar, hız düşer:** v_0 = rV/(kG). Bilinen yaklaşıklık
(motor.py): verim iki yönde simetrik uygulanır; gerçekte geri sürüşte fren torku Gτ_m/η
olurdu, model frenlemeyi az tahmin eder.

### 8.5 Yansıtılmış atalet

Rotor G kat hızlı döner; kinetik enerjisi ½J_m ω_m² = ½(G²J_m)ω². Tekerlekten bakınca rotor
G²J_m ataletli bir disktir; MJCF'te bu `armature` özelliğidir. Referansta G²J_m = 0,0108
kg·m², tekerleğin kendi ataletinin (0,00424) **2,5 katı**. Etkin kütleyi %54 artıran budur
(§5.3).

**İvme için en iyi oran.** Akım sınırında sabit τ_m ile tekerlek başına yük ataleti J_L'yi
hızlandıralım (kayma ve hız sınırı yok varsayımı): ω̇ = ηGτ_m/(J_L + G²J_m). G'ye göre türevi
sıfırlayınca **G* = √(J_L/J_m)**. Referansta J_L = (m/4)r² + J_t = 0,0322 kg·m² → G* ≈ 52.
Ama G > 49'da üçüncü kademe gelir (η = 0,729), boşta hız 1,54 m/s'ye düşer ve G = 30'da bile
kaymasız ivme (≈ 13,6 m/s²) μ = 0,8'de μg = 7,85 m/s²'yi aşar; çekiş zaten bağlayıcıdır.
**Atalet eşleştirme kuralı ancak darboğaz tork olduğunda anlamlıdır.** Tek bir "en iyi oran"
yoktur; hız, ivme, enerji ve kütle çekişir (§13).

### 8.6 İç sürtünme ve verim eğrisi

Boşta akım I0 motorun iç sürtünmesidir: τ_f = kI0 (sabit, Coulomb tipi). Mile çıkan tork
k(i − I0). Verim:

```
η_m(i) = k (i − I0) ω_m / (V i),   ω_m = (V − iR)/k    ⇒    η_m(i) = (1 − I0/i) (1 − i/I_s)
d ln η_m / di = 0   ⇒   I0 / (i (i − I0)) = 1 / (I_s − i)   ⇒   i* = √(I0 I_s),   η_maks = (1 − √(I0/I_s))²
```

M2: i* = √(0,2·12) = 1,55 A, η_maks = 0,76. M5'in I0'ı küçük: η_maks = 0,89; adındaki
"verimli" buradan gelir. Kodda iç sürtünme tekerlek ekleminde Coulomb sürtünmesidir:
ηGkI0 = 0,81·30·0,03·0,2 = **0,146 N·m** (referans); aynı eklemdeki yuvarlanma direnci
yalnızca 0,041 N·m. Referans robotta düz yolun en büyük kaybı motorun iç sürtünmesidir
(§10.2).

### 8.7 Batarya akım sınırı ve ısıl model

**Batarya.** Sürekli deşarj 3C (varsayımsal): I_maks = 3·Wh/V. Her kontrol periyodunun
başında, adım öncesi ω ile öngörülen batarya akımı I_b(u) = (Σ max(V_t i, 0)/η_s + P_sabit)/V
hesaplanır. I_b > I_maks ise dört görev oranı ortak bir s ∈ [0, 1] ile ölçeklenir (12 adım
ikiye bölme). **Referans robot duruşta, u = 1:** sürücü sınırında i = 8 A,
V_t·i = (8·2)·8 = 128 W; dört motor 4·128/0,95 + 5,26 = 544 W → 22,7 A. 150 Wh'lik bataryanın
sınırı 18,75 A. Ölçek s = 0,605, motor akımı 7,27 A, tekerlek torku 5,30 N·m (sürücü sınırı
5,83 yerine). Batarya küçüldükçe sınır düşer: küçük batarya hafiftir ama **fiziksel olarak
zayıf ivme** demektir.

**Isıl model.** Sargı sıcaklığının birinci dereceden vekili θ (1 = sürekli sınır):

```
θ' = ( (i/I_cont)² − θ ) / τ_ıs,   τ_ıs = 120 s,   θ(0) = 0
sabit i'de  θ(t) = (i/I_cont)² (1 − e^{−t/τ})   ⇒   θ = 1 anı  t* = −τ ln(1 − (I_cont/i)²)
```

Referans robot 7,27 A'de takılıp zorlanırsa t* = 15,1 s; 8 A'de 12,3 s. Kısa kalkış akımları
ihlal değildir; duvara 15 s yüklenmek ihlaldir. Kod her 20 ms'lik periyotta kesin üstel
güncelleme yapar: θ_k = aθ_{k−1} + (1 − a)r_k², a = e^{−0,02/120} = 0,99983.

**Neden önemli?** Kontrolcünün çıkışı u bütün gövdelerde aynı anlamdadır (gerilim oranı). Ama
aynı u farklı motor, dişli ve bataryayla bambaşka tork ve hız üretir. Gövde, kontrolcünün
dilini değiştirmeden sözlüğünü değiştirir (§12.1).

## 9. Mekanik güç

*Kod: `motor.Drive.power_terms` (p_em, p_wheel), `validation.check_climb_energy`, `check_no_free_energy`*

### 9.1 P = τω = Fv

F kuvveti dx yolunda dW = F·dx iş yapar; güç P = F·v. Dönmede dW = τ dθ, P = τω. Birim:
1 W = 1 N·m/s. Dişliden geçerken P_w = ηGτ_m · ω_m/G = ηP_m: dişli gücü artıramaz, yalnızca
tork ile hızı takas eder.

### 9.2 Motorun güç eğrisi

Tork doğrusunu (§8.1) hızla çarpalım:

```
P_m(ω_m) = τ_s ω_m (1 − ω_m/ω_0)          en büyük: ω_m = ω_0/2,   P_maks = τ_s ω_0/4 = V²/(4R)
```

O noktada akım I_s/2, giriş gücü V²/(2R): **en büyük güçte verim en fazla %50'dir** (iç
sürtünmesiz). M2: 400 rad/s'de 72 W çıkış, 144 W giriş. En büyük verim ise 1,55 A'dedir
(§8.6); iki nokta birbirinden çok uzak.

**Akım sınırı eğriyi keser.** I_peak < I_s/2 ise ω_0/2'ye ulaşılamaz. Sınırda güç P = kI_peak·ω,
köşe hızına kadar artar: ω_c = (V − I_peak R)/k. M4'te ω_c = (24 − 7,5)/0,06 = 275 rad/s ve
P = 412,5 W, katalogdaki V²/4R = 480 W değil. Batarya da keser: dört M2 en büyük güçte
4·144/0,95 + 5,26 = 612 W, yani 25,5 A çeker; 150 Wh'lik batarya izin vermez (§8.7).

### 9.3 Yerçekimi işi

Yokuşu v hızıyla çıkarken yerçekimine karşı güç mgv sin θ'dır. Δh yükselmenin enerjisi mgΔh,
yoldan bağımsız; batarya en az bunu öder: E_bat ≥ mgΔh. Doğrulamada (7c, V-ref, 20°, 3 m)
batarya 227,3 J verdi, potansiyel enerji 113,5 J arttı: **yaklaşık yarısı** yükseğe taşındı,
gerisi bakır, dişli, sürtünme ve sabit yüke gitti. Analitik tahminle fark %0,05.

Ters yön (7d): u = 0, 20° yokuş aşağı, 3 s. Bataryadan motora 0 J (3,6·10⁻¹⁵, yuvarlama).
Kazanılan kinetik enerji 0,29 J, kaybedilen potansiyel enerji 24,9 J; fark iç sürtünme ve
yuvarlanma direncinde ısıya döndü. **Bedava enerji yok.**

**Neden önemli?** Hızlı gitmek güç, güç enerji ister. "En güçlü motor" en verimli değildir ve
batarya izin vermeyebilir. Süre (f2) ile enerji (f3) arasındaki çekişmenin fiziği budur (§13).

## 10. Enerji verimliliği

*Kod: `motor.EnergyLedger`, `motor.Drive.power_terms`, `sim.Episode.result` (energy_J_tmax, J_per_m), `optim.evaluate` (f3)*

### 10.1 Güç zinciri ve defter özdeşliği

```
batarya ─► sürücü (η_s = 0,95) ─► motor uçları P_t = V_t i ─┬─ bakır kaybı i²R
                                                             └─ P_em = e i ─► dişli (1 − η) ─► tekerlek P_w = τ_w ω
tekerlekten sonra: iç sürtünme, yuvarlanma, yatak, kayma; kinetik ve potansiyel enerji
sabit yük: P_sabit = 4 W (elektronik) + 0,3 + 0,12·menzil + 0,004·FOV (sensör)  →  referans 5,26 W
```

Elektrik gücü bataryadan çekilen güçtür, mekanik güç tekerleğe ulaşan τ_w ω. Arada üç kayıp
var: sürücü, bakır, dişli. Kod her fizik adımında biriktirir:

```
P_bat = max(P_t, 0)/η_s        P_sürücü = max(P_t, 0)(1/η_s − 1)        P_cu = i²R        P_em = e i
P_t = P_cu + P_em              P_boşalt = max(−P_t, 0)   (motor üretiyorsa: fren direncinde ısı)
```

**Özdeşlik:** P_bat = P_sürücü + P_cu + P_em + P_boşalt. Kanıt: P_t = max(P_t, 0) − max(−P_t, 0)
olduğundan sağ taraf max(P_t,0)/η_s − max(P_t,0) + P_t + max(−P_t,0) = max(P_t,0)/η_s.
Doğrulamada (7a) göreli kapanış hatası 3,6·10⁻¹⁵, yalnızca yuvarlama. Motor geri sürülürse
(P_t < 0) üretilen güç bataryaya dönmez, boşaltılır: **batarya hiçbir koşulda enerji
kazanmaz.** İhtiyatlı bir seçimdir; gerçek bir sürücü bir kısmını geri kazanabilirdi.

### 10.2 Düz yolda sabit hız: enerji nereye gidiyor?

Referans robot, düz zemin, kararlı hız; güçler W cinsinden (`steady_power_analytic`). u = 0,7
satırı MuJoCo'da da 26,89 W ölçüldü (kontrol 7b).

| u | v (m/s) | i/motor (A) | sürücü | bakır | dişli | tekerlek | sabit | toplam | J/m |
|---|---|---|---|---|---|---|---|---|---|
| 0,2 | 0,47 | 0,27 | 0,27 | 0,58 | 0,87 | 3,72 | 5,26 | 10,71 | 22,6 |
| 0,5 | 1,27 | 0,29 | 0,74 | 0,68 | 2,53 | 10,77 | 5,26 | 19,98 | 15,7 |
| 0,7 | 1,80 | 0,31 | 1,08 | 0,75 | 3,76 | 16,04 | 5,26 | 26,89 | 14,9 |
| 1,0 | 2,59 | 0,33 | 1,66 | 0,86 | 5,81 | 24,78 | 5,26 | 38,37 | 14,8 |

u = 1'de tekerleğe giden 24,78 W'ın dökümü: motor iç sürtünmesi 15,13, yatak sönümü 5,38,
yuvarlanma 4,27 W. Düz yolda sabit hızda **yararlı iş sıfırdır** (kinetik ve potansiyel enerji
değişmiyor); bütün enerji ısıya gider. Gözlemler:

1. **Bakır kaybı küçük** (akım ≈ 0,3 A). Bakır kalkışta ve yokuşta önemlidir: 7,27 A'de motor
   başına i²R = 106 W, hepsi ısı.
2. **En büyük tüketici motor iç sürtünmesi** (I0). Düşük I0'lı M5 gibi bir motor burada kazanır.
3. **J/m hızla düşüyor.** Sabit yük metre başına P_sabit/v ister: 0,47 m/s'de tek başına
   11,1 J/m, 2,59 m/s'de 2,0 J/m. Coulomb tipi dirençlerin metre başına bedeli hızdan
   bağımsızdır (tekerlekte 7,5 N → 7,5 J/m), yatak sönümününki hızla artar. Bu varsayımsal
   katalogla referans robot için **en verimli düz yol hızı en yüksek hızdır**; yokuşta ya da
   başka bir katalogla durum değişebilir. Ama 2,59 m/s, 2,5 m/s'lik güvenlik hız sınırını
   (dinamik kısıt, §11.3) aşar: fizik "hızlı git" der, mühendislik kısıtı "bu kadar değil".

### 10.3 Neden J/m, COT değil?

Taşıma maliyeti COT = E/(mgd) boyutsuzdur ve farklı boyuttaki araçları karşılaştırmaya yarar;
referans robot en yüksek hızda COT = 14,8/(11,19·9,81) = 0,135. Ama AETHER'de her tasarım
**aynı 1 kg'lık yükü** taşıyor; mühendislik maliyeti mutlak enerjidir. COT kütleye böldüğü için
ağır tasarımları ödüllendirirdi: iki kat ağır ama 1,5 kat enerji harcayan robot COT'ta daha iyi
görünürdü. Amaç logaritmiktir:

```
f3 = log10( Σ_k E_k / max(Σ_k ilerleme_k, 0,05·K) )          K: parkur sayısı (eğitimde 3)
```

J/m 10'dan 3 000'e yayılabilir. Logaritmada eşit adımlar eşit **oranlardır**: 15 → 30 J/m ile
150 → 300 J/m aynı iyileşmedir. Referans robot düz yolda en yüksek hızda f3 ≈ log10 14,8 =
1,17 verir (dönüş ve kalkış olmadan).

### 10.4 Başarısız görev enerji verimli görünmemeli

Ham enerjiyle ölçseydik bir tuzak olurdu: 3. saniyede devrilen robot çok az enerji harcar, hiç
kıpırdamayan robot neredeyse hiç. Optimizasyon bu "verimliliği" hemen bulur. Kodda iki önlem
var:

```
1. Uzatma (başarısız bölüm):  E_tmax = E + max(P̄_son 2 s, P_sabit) · (t_max − t_bitiş)
2. Payda:                     J/m = E_tmax / max(ilerleme, 0,05 m)
```

**Örnek** (varsayımsal sayılar). Robot 4. saniyede devriliyor; 1,0 m ilerlemiş, 80 J harcamış;
yan yatmışken son 2 s ortalaması 6 W; t_max = 30 s. E_tmax = 80 + 6·26 = 236 J → 236 J/m; ham
hesap 80 J/m derdi. Başarılı bir tasarım 8 m'yi 6 s'de 150 J ile alırsa 18,8 J/m. Hiç
kıpırdamayan referans robot: E = 5,26·30 = 158 J, payda 0,05 m → 3 156 J/m, f3 ≈ 3,50.
Hiperhacim referans noktasının f3'ü de 3,5'tir (3 162 J/m, §13.3). Üstelik f1 ve f2
başarısızlığı doğrudan cezalandırır, seçim kuralı önce başarı sayısına bakar (§13.2).

**Neden önemli?** Optimize ettiğin ölçüt, optimizasyonun istismar ettiği ölçüttür. Her ölçüt
"bunu kandırmanın en ucuz yolu ne?" sorusuyla düşünülmeli. Aynı nedenle sayısal fizik hatası
(NaN, akıl dışı hız, 3 cm'den derin girişim) **başarısızlık ve kısıt ihlali** sayılır.

## 11. Genetik morfoloji

*Kod: `genome.Gene`, `genome.GENES`, `genome.decode/encode`, `body.build_robot`*

### 11.1 Genotip, fenotip, kod çözme

Genotip [0, 1] aralığında 15 sayılık bir vektördür; fenotip fiziksel robottur; aradaki eşleme
**kod çözmedir** (decode). Normalleştirilmiş uzayda bütün operatörler (SBX, mutasyon) aynı
ölçekte çalışır ve sınırlar basitleşir.

```
doğrusal:  p = lo + x (hi − lo)      logaritmik:  p = lo · (hi/lo)^x      ayrık:  i = min(⌊x n⌋, n − 1),  ters x = (i + 0,5)/n
```

| Gen | Aralık | Ölçek | x (referans) | Değer |
|---|---|---|---|---|
| chassis_length / chassis_width | 0,25–1,00 / 0,20–0,80 m | doğrusal | 0,467 / 0,333 | 0,60 / 0,40 m |
| wheelbase / track | 0,15–1,00 / 0,25–1,10 m | doğrusal | 0,294 / 0,318 | 0,40 / 0,52 m |
| wheel_diameter / wheel_width | 0,10–0,50 / 0,03–0,15 m | doğrusal | 0,250 / 0,250 | 0,20 / 0,06 m |
| motor | M1–M5 | ayrık | 0,300 | M2 |
| gear_ratio | 3–80 | log | 0,701 | 30 |
| battery_wh | 20–600 Wh | log | 0,592 | 150 Wh |
| battery_x / electronics_x / sensor_x | 0–1 | doğrusal | 0,5 / 0 / 1 | orta / arka / ön |
| sensor_height | 0–0,40 m | doğrusal | 0,375 | 0,15 m |
| sensor_range / sensor_fov | 0,5–8 m / 30–270° | doğrusal | 0,467 / 0,375 | 4 m / 120° |

**Neden logaritmik?** Redüksiyonu 3'ten 4'e çıkarmak büyük, 79'dan 80'e çıkarmak küçük bir
değişikliktir. Logaritmik ölçekte eşit Δx eşit **oran** demektir: Δx = 0,1 → G × 1,389,
batarya × 1,405. Doğrusal ölçekte x = 0 → 0,1 arası G'yi 3'ten 10,7'ye (× 3,6), x = 0,9 → 1
ise 72,3'ten 80'e (× 1,1) çıkarırdı; mutasyonun etkisi aralığın neresinde olduğuna bağlı olurdu.

**Ayrık gen.** Motor geninde [0, 0,2) → M1, [0,2, 0,4) → M2, …. Aralık içindeki değişimler
nötrdür (düz platolar). Daha önemlisi, motorların sırası **anlamsızdır**: M5 "verimli" gücüyle
M3 ile M4 arasında. SBX bu geni sürekli sayı gibi işler; M1 (x = 0,1) ile M5 (x = 0,9)
ebeveynlerinin "ortalaması" x ≈ 0,5, yani M3 olur. "Ortalama motor" fiziksel bir anlam taşımaz;
bu yüzden optimizasyon motor genini ayrıca %5 olasılıkla baştan çeker.

### 11.2 Türetilen nicelikler gen değildir

Kütle, KM, atalet, maliyet, en büyük tork ve verim bileşenlerden hesaplanır. Üç nedeni var.
(1) **Fiziksel tutarlılık:** kütle bir gen olsaydı evrim 600 Wh'lik bataryayı 100 g'a
koyabilirdi; enerji yoğunluğu (130 Wh/kg, varsayımsal) bu "bedava enerjiyi" engeller.
(2) **İmkânsız kombinasyon yok:** motor torku ve hızı ayrı genler olsaydı evrim hem çok güçlü
hem çok hızlı bir motor seçerdi; katalog ikisini aynı (V, R, k)'den türetir. (3) **Daha az
gen**, daha küçük arama uzayı.

| Gen(ler) | Türetilen |
|---|---|
| wheel_diameter, wheel_width | tekerlek kütlesi ρπr²w, ataleti, C_rr = μ_r/r, maliyeti |
| motor, gear_ratio | kademe sayısı, η, motor+dişli kütlesi ve boyu, gain, bias, armature |
| battery_wh | kütle Wh/130 + 0,05 kg; hacim Wh/250 L; boyu; I_maks = 3·Wh/V |
| sensor_range, sensor_fov | sensör kütlesi, gücü, maliyeti |
| hepsi | m, c, I, aks yükleri, devrilme açıları |

**Konum genleri kesirdir.** battery_x ∈ [0, 1] → x_b = (x − 0,5)(L − 2t − l_b). Batarya bu
yüzden şasinin dışına **taşamaz**; yalnızca başka bileşenlerle çakışabilir, o da bir kısıttır.

### 11.3 Kısıtlar ve basamaklı uyum yüzeyi

Kısıtlar g(x) ≤ 0 biçimindedir; pozitif değer ihlalin büyüklüğüdür (metre). On statik kısıt
var: tekerlek-şasi çakışması, ön-arka tekerlek çakışması, aks şasi dışında, yerden yükseklik
(≥ 15 mm), motor yüksekliği, motorların genişliği, batarya bandı, batarya uzunluğu,
elektronik, batarya-elektronik çakışması. Örnek: ön-arka çakışmada g = (2r + 0,01) − L;
referansta 0,21 − 0,40 = −0,19 m (bol pay). Statik ihlalli aday **simüle edilmez** ve bütçeden
bölüm harcamaz; CV = 10·Σmax(0, g) + 1 ile işaretlenir. Dinamik kısıtlar simülasyonda ölçülür:
batarya akımı (1 s kayan ortalama > 1,1 × 3C ya da 20 ms ortalaması > 2 × 3C), motor ısıl
(θ_maks > 1), batarya kapasitesi, güvenlik hız sınırı (v_maks > 2,5 m/s), sayısal anomali.
**Görev başarısızlığı ile kısıt ihlali ayrı tutulur**: devrilmek bir başarısızlıktır, motoru
yakmak bir ihlal.

Sürekli bir gen basamaklı bir fenotip üretebilir. G = 49'u geçince kademe sayısı 2'den 3'e
çıkar: verim 0,81 → 0,729, kütle ve maliyet bir anda artar. Motor geni beş düz platodan
oluşur. Uyum yüzeyi pürüzsüz değildir; türev temelli yöntemler zorlanır, evrimsel arama türev
istemez. Topoloji sabittir (dört tekerlek, kızaklı sürüş). Sims (1994a, 1994b) gövdenin
**yapısını da** graf olarak evrimleştirdi; Lipson ve Pollack (2000) evrimleşmiş tasarımları
fiziksel olarak üretti. AETHER V0.5 parametrik morfolojiyle başlıyor.

**Neden önemli?** Gen tasarımı arama uzayını belirler. Kötü bir kodlama (doğrusal G, gen
olarak kütle) evrimi ya yavaşlatır ya da fiziksel olmayan çözümlere götürür.

## 12. Beyin ve gövdenin birlikte optimizasyonu

*Kod: `optim.ARMS`, `optim.Run._offspring`, `optim.make_controller`, `control.NeuralController`, `control.ClassicController`*

### 12.1 Arama uzayı ve bağlaşım

Gözlem 14 sayı (hedef yönü ve uzaklığı, hız, sapma, eğim, yatış, 7 ışın), çıkış 2 sayı
(u_sol, u_sağ). Sinir ağı 14 → 12 → 2, tanh; parametre sayısı (MATEMATIK_V02 §3.1 kuralı)
(14 + 1)·12 + (12 + 1)·2 = 206. Bütün kollara aynı bütçe: 3 000 bölüm.

| Kol | Evrilen | Boyut |
|---|---|---|
| ref | hiçbiri (referans gövde + klasik kontrolcü) | 0 |
| brain | sinir ağı, gövde sabit | 206 |
| body | gövde, klasik kontrolcü sabit ("genel kontrolcü") | 15 |
| coevo | gövde + sinir ağı | 221 |
| coevo_classic | gövde + klasik kontrolcünün 8 parametresi | 23 |
| random | gövde + sinir ağı, rastgele örnekleme | 221 |

Uyum f(gövde, beyin) toplanabilir değildir: f ≠ f₁(gövde) + f₂(beyin); en iyi beyin gövdeye
bağlıdır. Somut örnek, duruşta u = 0,5:

| Gövde | Motor, G | Tekerlek torku | Toplam itiş | Kütle |
|---|---|---|---|---|
| V-ref | M2, 30 | 4,37 N·m | 175 N | 11,19 kg |
| V-small | M1, 20 | 0,53 N·m | 36 N | 5,33 kg |

Aynı komut, 8 kat farklı tork. Referans gövdede "yavaşça yaklaş" anlamına gelen bir ağırlık,
küçük gövdede "neredeyse dur" anlamına gelir. Kontrolcünün girdi-çıktı **anlamı** aynı, kapalı
çevrim dinamiği farklı.

### 12.2 Birlikte evrim neden daha zor olabilir?

1. **Boyut.** 221 boyut 15'ten çok daha geniştir. Bütçe sabit (3 000 bölüm, K = 3 → en fazla
   ≈ 1 000 değerlendirme); boyut başına örnek seyrekleşir.
2. **Uyumsuzluk.** Gövde mutasyonu kontrolcünün bütün ayarını eskitir. Yeni gövde potansiyel
   olarak daha iyi olsa bile eski beyinle değerlendirilince genellikle kötü çıkar; seçilim
   morfolojik yeniliği, beyin uyum sağlamadan eler. Cheney ve ark. (2018) bunu gösterir ve bir
   çare önerir: gövdesi yakın zamanda değişmiş bireylerin üstündeki seçilim baskısını geçici
   olarak azaltmak ("morfolojik yenilik koruması").
3. **Gürültü.** Uyum yalnızca 3 eğitim parkurunda ölçülür; şanslı bir parkur seti şanslı bir
   tasarımı öne çıkarabilir.

Öte yandan gövde kontrolü **kolaylaştırabilir**. Pfeifer ve Bongard (2006) bunu bedenlenmiş
bilişin temel fikri olarak savunur: gövde hesaplamanın bir kısmını yapar. Alçak ve geniş bir
robot eğimde dikkatli kontrol istemez; devrilme payını fizik sağlar. `body` kolu bu soruyu
sorar: genel bir kontrolcü + iyi bir gövde yeter mi?

**Neden sinir ağına çaprazlama yok?** Gizli birimlerin sırası değiştirilirse ağ işlevsel
olarak aynı kalır; iki ebeveyn aynı işlevi farklı sırayla kodlayabilir ve ağırlıklarını
karıştırmak çoğu zaman ikisini de bozar. Bu yüzden ağa yalnızca Gauss mutasyonu uygulanır
(σ = 0,04, bütün ağırlıklar). Gövde genlerinin koordinatları anlamlıdır (metre, Wh); SBX
uygundur. `brain` kolu isteğe bağlı olarak OpenAI-ES (Salimans ve ark. 2017; V0.2'deki
uygulama) ile de koşabilir; ES skaler uyum ister, orada amaçlar ağırlıklı toplamla
birleştirilir (§13.2).

### 12.3 Doğal seçilimden yapay seçilime

| | V0.3–V0.4 (doğal seçilim) | V0.5 (yapay seçilim) |
|---|---|---|
| Seçimi kim yapar | Ekoloji: enerji, besin, üreme | Açıkça yazılmış amaçlar f1–f3 ve kısıtlar |
| Uyum | Sonradan ölçülen bir nicelik | Önceden tanımlanmış bir hedef |
| Nüfus | Örtüşen kuşaklar, sürekli doğum ve ölüm | Kuşaklı, (μ + λ) elitizm |
| Varyasyon | Doğumda mutasyon | SBX + polinom mutasyon + Gauss |
| Tehlike | Soy tükenmesi | Ölçütün istismarı (§10.4) |

Darwin'in benzetmesindeki yetiştirici gibi, seçimi burada biz yapıyoruz. Sonuçlar "neyin
hayatta kaldığını" değil, **"bu simülatörde amacın neyi ödüllendirdiğini"** söyler. Amaç kötü
yazılmışsa evrim yanlış şeyi kusursuz biçimde optimize eder.

**Adil karşılaştırma.** Aynı koşu seed'inde bütün kollar aynı ilk sinir ağlarını ve gövdeleri
çeker, aynı eğitim parkurlarını ve sensör gürültüsünü görür (ortak rastgele sayılar,
MATEMATIK_V04 §13.5); kollar arası fark eşleştirilmiş olarak ölçülür. İstatistik birimi
bağımsız koşudur, birey değil.

**Neden önemli?** V0.5'in ana sorusu, gövde ile beynin birlikte evriminin ayrı ayrı evrimden
iyi olup olmadığıdır. Cevap, sorunun kendisi kadar deney tasarımına bağlıdır: aynı bütçe, aynı
parkurlar, aynı seçim kuralı.

## 13. Pareto optimalite

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `pareto.dominates`, `pareto.pareto_indices`, `pareto.hypervolume`, `optim.evaluate` (f1–f3), `optim.select_best`, `optim.HV_REF`*

### 13.1 Çok amaçlı problem ve baskınlık

```
en küçükle  F(x) = (f1, f2, f3)     koşul: g(x) ≤ 0
f1 = ortalama hedef açığı       başarıda 0, değilse min(1, d_son/d_0); koridorda 1 − rota ilerlemesi/rota boyu
f2 = ortalama süre / t_max      başarısızlıkta 1
f3 = log10(enerji / ilerleme)   J/m (§10.3)
```

Üçü de küçültülür ve çatışırlar: hızlı olmak (f2 ↓) güç ister (f3 ↑); büyük batarya güçlü
ivme verir ama kütle ekler. Tek bir "en iyi" tasarım yoktur; **en iyi ödünleşimler** vardır.

```
a ≺ b  (a, b'yi baskınlar)   ⇔   her i için aᵢ ≤ bᵢ   ve   en az bir j için aⱼ < bⱼ
```

"a hiçbir amaçta kötü değil, en az birinde daha iyi." Baskınlık yansımasızdır (a ⊀ a),
geçişlidir (a ≺ b, b ≺ c ⇒ a ≺ c) ama **tam değildir**: çoğu çift karşılaştırılamaz (biri bir
amaçta, öbürü başka amaçta iyi). **Pareto kümesi**, hiçbir uygulanabilir tasarımın
baskınlamadığı tasarımlardır; **Pareto cephesi** onun amaç uzayındaki görüntüsüdür. **İdeal
nokta** her amacın ayrı ayrı en iyisidir (genelde ulaşılamaz); **nadir nokta** cephedeki her
amacın en kötüsü.

**Küçük örnek** (f2, f3): P = (0,40; 1,30), Q = (0,45; 1,40), R = (0,55; 1,10). P ≺ Q
(0,40 < 0,45 ve 1,30 < 1,40). P ile R karşılaştırılamaz (P f2'de, R f3'te iyi); Q ile R de.
Cephe {P, R}; Q'yu R değil P eler.

### 13.2 Neden tek bir ağırlıklı uyum yetmez?

Ağırlıklı toplam S_w(x) = Σ wᵢfᵢ(x), wᵢ > 0. (1) S_w'nin her en küçüğü Pareto optimaldir: bir
tasarım onu baskınlasaydı S_w'si daha küçük olurdu. (2) Ama **her Pareto noktası bir S_w'nin en
küçüğü değildir**; yalnızca cephenin dışbükey zarfındaki noktalar bulunabilir (Das ve Dennis
1997). **Örnek:** A = (0; 1), B = (0,6; 0,6), C = (1; 0), üçü de Pareto optimal. w₁ = w,
w₂ = 1 − w ile S(A) = 1 − w, S(B) = 0,6, S(C) = w; her w için min(w, 1 − w) ≤ 0,5 < 0,6.

B hiçbir ağırlıkla seçilmez. Oysa B dengeli bir ödünleşimdir ve belki istediğimiz tasarımdır;
cephenin içbükey bir girintisinde durduğu için ağırlıklı toplam onu göremez. Ayrıca ağırlıklar
tercihi ödünleşimleri **görmeden önce** sabitler ve amaçların ölçeği farklıdır (f3 log J/m, f2
oran); ölçek değişince ağırlıkların anlamı da değişir. AETHER'de iki bilinçli skalerleştirme var:

- **ES** (`_es_step`): uyum = −(f1 + 0,5·f2 + 0,05·f3) − 10·CV. ES skaler bir gradyan tahmini
  yaptığı için zorunlu; cephenin tek bir yönünü görür.
- **Son seçim** (`select_best`, ön kayıtlı): CV = 0 olanlar içinde önce en çok başarılı
  parkur, sonra en küçük f1, f2 ve f3. Bu bir **sözlük sırasıdır** ve aramadan **sonra**
  uygulanır: NSGA-II cephenin tamamını korur, rapor tek bir tasarım seçer. (f1 sonradan
  eklendi: hiçbir aday başarılı değilken eski kural hedefe en yakın adayı değil, en düşük J/m'li
  adayı seçiyordu; TEKNIK_KARAR Ek A.)

### 13.3 Hiperhacim

A kümesinin r referans noktasına göre hiperhacmi, A'nın baskınladığı ve r ile sınırlanan
bölgenin hacmidir (Λ: Lebesgue ölçüsü):

```
HV(A; r) = Λ( ⋃_{a ∈ A} [a, r] )          [a, r]: a ile r arasındaki kutu
```

Zitzler ve Thiele (1999) bu ölçütü "kaplanan uzayın büyüklüğü" adıyla kullandı. Yalnızca
baskınlanmayan noktalar katkı verir; cepheye yeni bir baskınlanmayan nokta eklemek HV'yi
büyütür; bir küme ötekini baskınlıyorsa HV'si büyüktür. Bu yüzden tek sayıyla cephe
karşılaştırmanın en güvenilir yollarından biridir. Ama **referans noktasına ve amaç ölçeğine
bağlıdır**: kollar ancak aynı r ile karşılaştırılır.

**2B hesap.** Noktaları f1'e göre sırala; her nokta, bir öncekinin f2'si ile kendi f2'si
arasında bir dilim ekler: HV = Σᵢ (r₁ − xᵢ)(y_{i−1} − yᵢ), y₀ = r₂. **Örnek:** r = (1; 1),
P1 (0,2; 0,9), P2 (0,3; 0,5), P3 (0,6; 0,4), P4 (0,9; 0,1):

```
P1: 0,8 · 0,1 = 0,08      P2: 0,7 · 0,4 = 0,28      P3: 0,4 · 0,1 = 0,04      P4: 0,1 · 0,3 = 0,03      HV = 0,43
```

P3'ü çıkarınca HV = 0,08 + 0,28 + 0,1·0,4 = 0,40: P3'ün **kendine özgü katkısı** 0,03. 3B'de
kod son amaç boyunca dilimler ve her dilimde 2B hesabı yapar; küçük cepheler için kesin hesap
ucuzdur. AETHER'de r = (1; 1; 3,5): f1 = 1 ya da f2 = 1 olan (her parkurda tamamen başarısız)
noktalar ve f3 ≥ 3,5 (≥ 3 162 J/m) olanlar katkı vermez. HV her kuşakta uygulanabilir nüfus
üzerinden kaydedilir.

**Neden önemli?** Tek bir "en iyi tasarım" yerine ödünleşim eğrisini görmek mühendise karar
özgürlüğü bırakır: 0,1 daha kısa süre için ne kadar enerji vermeye razıyım? Bu soru
optimizasyondan sonra sorulmalı, önce değil.

## 14. NSGA-II ve baskınlanmayan sıralama

> Bu konunun alıştırması V0.5_GOREVLER.md'de; çözüm burada verilmez.

*Kod: `pareto.nondominated_sort`, `crowding_distance`, `constrained_dominates`; `optim.Run._ranks`, `_tournament`, `_offspring`, `_survive`, `sbx`, `poly_mutation`*

### 14.1 Genel akış

NSGA-II (Deb ve ark. 2002) bir kuşakta:

```
P_t (N birey) ─ikili turnuva─► ebeveynler ─SBX + mutasyon─► Q_t (N çocuk)
R_t = P_t ∪ Q_t (2N) ─baskınlanmayan sıralama─► cepheler F1, F2, …
P_{t+1}: cepheleri sırayla doldur; sığmayan son cepheyi kalabalık mesafesine göre kes
```

**Elitizm:** ebeveynler çocuklarla yarışır; iyi bir birey daha iyisi gelmeden kaybolmaz. AETHER
ayarları: N = 32, K = 3 eğitim parkuru, bütçe 3 000 bölüm (uygulanabilir aday 3 bölüme, statik
ihlalli aday 0 bölüme mal olur), çaprazlama olasılığı 0,9, SBX η_c = 15, polinom mutasyon
η_m = 20, HV referansı (1; 1; 3,5).

### 14.2 Baskınlanmayan sıralama: fikir

Amaç nüfusu katmanlara ayırmak: **F1** bütün nüfusta kimsenin baskınlamadığı bireyler, **F2**
F1 çıkarılınca kimsenin baskınlamadığı bireyler, ve böyle sürer. Saf yol "baskınlanmayanları
bul" işlemini her cephe için baştan tekrarlar; her tekrar O(MN²) karşılaştırma ister (M amaç,
N birey), en kötü durumda N tekrar: O(MN³). Deb ve ark. (2002) her çifti **bir kez**
karşılaştırır ve her birey için iki şey kaydeder: kaç kişi onu baskınlıyor ve o kimleri
baskınlıyor. F1, sayacı sıfır olanlardır. Bir cephe çıkarılınca onun baskınladıklarının
sayaçları azalır; sıfıra düşenler bir sonraki cepheyi oluşturur. Toplam zaman O(MN²), bellek
O(N²).

**Elle örnek** (f2, f3; küçük iyi):

| Tasarım | f2 | f3 | Onu baskınlayanlar | Sayaç |
|---|---|---|---|---|
| A | 0,40 | 1,30 | — | 0 |
| B | 0,55 | 1,10 | — | 0 |
| C | 0,45 | 1,40 | A | 1 |
| D | 0,70 | 1,05 | — | 0 |
| E | 0,60 | 1,25 | B | 1 |
| F | 0,80 | 1,50 | A, B, C, D, E | 5 |

```
F1 = {A, B, D}
F1 çıkınca: C 1 → 0, E 1 → 0, F 5 → 2        F2 = {C, E}
F2 çıkınca: F 2 → 0                          F3 = {F}
```

A ile E karşılaştırılamaz (A f2'de, E f3'te iyi); E'yi yalnızca B baskınlar. Bir tasarımın
kaçıncı cephede olduğunu "iyi" olması değil, **kimin onu her yönden geçtiği** belirler.

### 14.3 Kalabalık mesafesi

Aynı cephedeki bireyler arasında seçim gerekiyorsa **seyrek bölgedekiler** tercih edilir;
böylece cephe tek bir noktaya çökmez. Her amaç m için cepheyi f_m'ye göre sırala:

```
uçlar: d = ∞          içerdeki i: d_i += ( f_m(i+1) − f_m(i−1) ) / ( f_m^maks − f_m^min )
```

Amaçlar üzerinden toplanır; geometrik anlamı komşuların oluşturduğu kutunun normalleştirilmiş
yarı çevresidir. **Örnek** (§13.3'teki dört nokta; aralıklar 0,7 ve 0,8): P1, P4 uç (∞);
P2 = 0,4/0,7 + 0,5/0,8 = 1,196; P3 = 0,6/0,7 + 0,4/0,8 = 1,357. P3 daha yalnız; kesimde P3
kalır. **Kalabalık karşılaştırması** ≺_n: i, j'den iyidir ⇔ cephesi daha iyi, ya da cephe aynı
ve kalabalık mesafesi daha büyük.

**Kodda bir ayrıntı.** Bir amaç cephe boyunca sabitse (örneğin cephedeki bütün tasarımlar her
parkurda başarılı, f1 = 0), o amacın "ucu" yoktur: sıralama yalnızca indeks sırasıdır. Deb ve
ark.'nın (2002) özgün tarifi bu durumda da ilk ve son elemana ∞ verir; böylece iki üye keyfi
olarak korunur. AETHER bu amacı **atlar** (V0.5'te, ana deneylerden önce düzeltildi). Sen kendi
uygulamanda hangisini seçeceğine karar ver; testler sabit amaçlı küme kullanmaz.

### 14.4 Kısıtlı baskınlık

Deb (2000) ceza katsayısı gerektirmeyen üç kural önerir; NSGA-II'nin kısıtlı sürümü bunu
kullanır: (1) uygulanabilir (CV = 0) her zaman uygulanamazı yener; (2) ikisi de
uygulanamazsa CV'si küçük olan yener; (3) ikisi de uygulanabilirse Pareto baskınlığı. Ceza
yöntemi (f + R·CV) R'yi ayarlamayı gerektirir: küçük R uygulanamaz çözümleri öne çıkarır,
büyük R uygulanabilir bölgenin sınırını keşfettirmez. Kurallar bu ayarı ortadan kaldırır.

```
X = (0; 0,62; 1,35), CV = 0        Y = (0; 0,40; 1,10), CV = 0,05
W = (0; 0,55; 1,50), CV = 0        Z = (0; 0,35; 1,00), CV = 0,30
X ≺ Y (kural 1; Y'nin amaçları daha iyi olsa da)      Y ≺ Z (kural 2)      X ? W (kural 3: karşılaştırılamaz)
```

CV farklı birimlerdeki ihlallerin toplamıdır; toplamadan önce ölçeklemek gerekir. AETHER
statik ihlali (metre) 10 ile çarpar ve 1 ekler; dinamik ihlaller zaten oran (ör. θ_maks − 1).

**İkili turnuva.** Nüfustan rastgele iki birey çekilir (yerine koyarak), ≺_n'ye göre iyisi
ebeveyn olur. En iyi birey bir turnuvaya 1 − (1 − 1/N)² ≈ 2/N olasılıkla girer ve kazanır; N
turnuvada beklenen kopya sayısı ≈ 2 (N = 32'de 1,97). En kötü birey ancak iki kez birden
çekilirse seçilir (1/N²). Baskı ılımlıdır: en iyiler çoğalır ama nüfus hemen tek bireyin
kopyalarına dönmez.

### 14.5 SBX: benzetimli ikili çaprazlama

Deb ve Agrawal (1995), ikili kodlamadaki tek noktalı çaprazlamanın yayılma davranışını gerçek
sayılarda taklit eden bir operatör önerdi. Ebeveynler a, b; çocuklar:

```
c₁ = ½ [ (1 + β) a + (1 − β) b ]          c₂ = ½ [ (1 − β) a + (1 + β) b ]
p(β) = ½ (η_c + 1) β^η_c   (β ≤ 1)          p(β) = ½ (η_c + 1) / β^(η_c + 2)   (β > 1)
u ~ U(0,1):   β = (2u)^{1/(η_c+1)}  (u ≤ 0,5)          β = (1/(2(1 − u)))^{1/(η_c+1)}  (u > 0,5)
```

İki özellik: ortalama korunur (c₁ + c₂ = a + b) ve yayılma β ile ölçeklenir
(c₂ − c₁ = β(b − a)). Ebeveynler birbirinden uzaksa çocuklar da uzağa yayılır; arama ölçeği
nüfusun çeşitliliğini kendiliğinden izler. **Sayılarla:** η_c = 15, a = 0,3, b = 0,5, u = 0,9
→ β = 5^{1/16} = 1,1058, c₁ = 0,2894, c₂ = 0,5106 (toplam 0,8, fark 0,2212 = 1,1058·0,2).
η_c = 15'te β çoğunlukla 1'e yakındır: P(β > 1,2) = ½·1,2⁻¹⁶ = 0,027, P(β < 0,8) = ½·0,8¹⁶ =
0,014. Kod her gene 0,5 olasılıkla uygular, sonucu [0, 1]'e kırpar.

### 14.6 Polinom mutasyon

Sınırlı sürüm (Deb 2001'de anlatılan, NSGA-II ile kullanılan biçim). x ∈ [0, 1], u ~ U(0, 1):

```
u < 0,5:   δ = [ 2u + (1 − 2u)(1 − x)^{η+1} ]^{1/(η+1)} − 1
u ≥ 0,5:   δ = 1 − [ 2(1 − u) + 2(u − 0,5) x^{η+1} ]^{1/(η+1)}            x' = x + δ
```

Sınıra yakın genlerde dağılım sıkışır ve çocuk [0, 1] dışına çıkmaz. Sınırlardan uzakta
(x^{η+1} ≈ 0) yoğunluk p(δ) = ½(η + 1)(1 − |δ|)^η olur ve ortalama sıçrama
E|δ| = (η + 1)∫₀¹ δ(1 − δ)^η dδ = (η + 1)·B(2, η + 1) = 1/(η + 2); η = 20'de 0,045. Fiziksel
anlamı: tekerlek çapında (aralık 0,4 m) ortalama 1,8 cm, redüksiyonda (log ölçek) ortalama
× 1,16. **Sayılarla:** x = 0,5, u = 0,75, η = 20 → δ = 1 − 0,5^{1/21} = 0,0325, x' = 0,5325.
Gen başına olasılık p_m = 1/15: kuşak başına ortalama bir gen değişir. Ek olarak motor geni %5
olasılıkla baştan çekilir (§11.1); sinir ağına Gauss mutasyonu uygulanır (σ = 0,04, §12.2).

**Neden önemli?** NSGA-II'nin her parçasının bir görevi var: sıralama yakınsamayı, kalabalık
mesafesi çeşitliliği, kısıt kuralları uygulanabilirliği, SBX ve mutasyon keşfi sağlar. Bir
parçayı değiştirmek dengeyi değiştirir.

## 15. Yumuşak temas simülasyonunun sınırları

*Kod: `mjcf.scene_xml` (`cone="elliptic"`, `impratio="10"`), `mjcf.robot_xml` (`condim="3"`, `frictionloss`); doğrulama 3a–3e, 6, 8a–8c*

### 15.1 MuJoCo'nun temas modeli

Rijit temasın klasik modeli **tamamlayıcılıktır**: cisimler ya değer ve kuvvet vardır, ya ayrıdır
ve kuvvet yoktur. Bu türevlenemeyen ve çözmesi zor bir problemdir. MuJoCo katı
tamamlayıcılıktan vazgeçer (Todorov 2014): temas kuvvetlerini dışbükey bir optimizasyonla
bulur ve her kısıtı **yumuşak** uygular. Her kısıtın bir referans ivmesi vardır:
a_ref = −b·(Jv) − k·r (r: kısıt ihlali, ör. girişim derinliği). Bu bir yay-sönümleyicidir.
Zaman sabiti ve sönüm oranı `solref` ile verilir (varsayılan 0,02 s ve 1); `solimp` kısıtın ne
kadar "sert" uygulandığını belirleyen empedansı d ∈ (0, 1) ayarlar (varsayılan 0,9; 0,95;
0,001; 0,5; 2). Sonuçları:

- **Küçük girişim olur.** Dinlenmede 0,14 mm ölçüldü (8c).
- **Yapışma tam değildir.** `impratio = 10` sürtünmeyi normal kuvvetten "sert" yapar: yavaş
  kaymayı azaltır, μ'yü değiştirmez, tam yapışma da garanti etmez.
- **Eklem sürtünmesi de yumuşak bir kısıttır.** Yuvarlanma direnci ve motor iç sürtünmesi
  `frictionloss` olarak durur; bu kısıtlarda yay yoktur (k = 0), yalnızca sönüm. Doğrulamada
  tekerleği eklem sürtünmesiyle (10⁴) kilitlemek yetmedi: tekerlek yavaşça döndü ve kayma açısı
  4–9° erken ölçüldü; rijit bağlantıyla hata 0,08°'ye indi (C2).
- **condim = 3:** temas yalnızca kayma sürtünmesi taşır. condim = 6'daki yuvarlanma sürtünmesi
  düz sürüşte dikey titreşim üretiyordu (normal kuvvet ortalaması 110 N, standart sapması
  53 N); yuvarlanma direnci bu yüzden ekleme taşındı (C1).

### 15.2 Doğrulama ne söyledi?

**Geçenler:** temas düzeyinde Coulomb yasası (kayan gövdenin durma mesafesi, %0,4), kayma
başlangıcı tan θ = μ (≤ 0,08°), statik normal kuvvetler (toplam %1, aks payı %3 içinde),
serbest düşme, eğimde tutunma ve gereken tork (%0,6).

**Geçmeyen: kızaklı dönüş** (3a, 3b, 3e). MuJoCo, bağımsız Coulomb modeline göre %13–41 yavaş
dönüyor (§2.4). İnceleme:

1. Bağımsız zaman alanı modeli yarı-statik çözümle aynı duruma yakınsıyor (−5,230 rad/s);
   model hesabı doğru.
2. Tekerlek hızları **sabit tutulunca** MuJoCo, Δt → 0 iken modele yaklaşıyor (§16.3).
3. **Motorla sürülünce** sonuç Δt'den ve çözücü ayarlarından bağımsız: −3,72 … −3,81 rad/s;
   model −5,23 diyor.
4. MuJoCo'da tekerlek hızları asimetrik (ön sağ −18,7, arka sağ −24,0 rad/s) ve robot dikey
   mikro-zıplama yapıyor (adımların ~%60'ında temas yok). 3B rijit şasi, sürtünme
   momentleriyle tekerlek yüklerini dinamik olarak yeniden dağıtıyor; düzlemsel, statik yüklü
   model bunu içermiyor.
5. Fark tasarıma bağlı: 16 rastgele gövdede sim/model oranı 0,86 ± 0,21.

Hangisi gerçeğe yakın? Lastik ve süspansiyon esnekliğine bağlı; gerçek ölçüm olmadan
doğrulanamaz. Gerçek kızaklı robotlar da ideal kinematikten büyük sapmalar gösterir (§2.3).
**V-farm ivmelenme** (kontrol 2) da geçmedi (%3,3–5,3): hata patinajlı kalkışta, 0,04–0,13 s
arasında %3'ü aşıyor ve 0,17 s'den sonra %1'in altına iniyor. Analitikteki yük aktarımı
yarı-statik, MuJoCo'da yunuslama ve zıplama dinamiği var.

**Neden önemli?** Bu iki sınırlama nedeniyle evrim sonuçları **doğrulanmış robot tasarımı
olarak sunulmaz**; "bu simülasyon modeli içinde bulunan tasarımlar" olarak sunulur.
Optimizasyon modelin hatalarını da optimize eder: dönüş MuJoCo'da "pahalıysa" evrim dönüşten
kaçınan tasarımları seçebilir ve bu tasarımlar gerçekte farklı davranabilir.

## 16. Zaman adımı doğruluğu

*Kod: `mjcf.PHYS_DT` (2 ms), `sim.SimSettings.ctrl_dt` (20 ms), `validation.check_timestep`*

### 16.1 Ayrıklaştırma hatası ve kararlılık

Simülatör sürekli zamanı Δt adımlarıyla yaklaşıklar. En basit şema Euler:
x_{n+1} = x_n + Δt·f(x_n); yerel hata O(Δt²), küresel hata O(Δt): Δt yarıya inince hata da
yaklaşık yarıya iner. Pürüzsüz olmayan kuvvetler (sürtünme yönü, temasın açılıp kapanması) bu
oranı bozabilir. Kararlılık için test denklemi ẋ = −x/T (T: zaman sabiti):

```
açık Euler:   x_{n+1} = (1 − Δt/T) x_n        kararlı ⇔ Δt < 2T
örtük Euler:  x_{n+1} = x_n / (1 + Δt/T)      her Δt'de kararlı
```

AETHER'de en hızlı mekanik süreç, zıt EMK sönümüyle frenlenen tekerleğin hızıdır (§8.2).
Zaman sabiti T = J/(b − bias), J = J_t + G²J_m. Referans robotta T = 0,01504/0,330 = 45,6 ms;
tasarım uzayının en küçüğü ≈ 14 ms (M4, G ≈ 7, tek kademe). Δt = 2 ms bundan en az 7 kat
küçük; açık Euler bile kararlı olurdu. `implicitfast` yine de hız bağımlı kuvvetleri (sönüm,
aktüatör bias'ı) örtük çözer; MuJoCo belgelerine göre Euler'e yakın maliyetle daha kararlıdır
ve Coriolis ile merkezkaç terimlerini örtük kısımdan düşürür. **Temas:** MuJoCo belgeleri
`solref` zaman sabitinin zaman adımının en az iki katı olmasını ister ve bunu (`refsafe`
açıkken) kendisi zorlar. Bizde 0,02/0,002 = 10 kat; pay geniş.

### 16.2 Kontrol periyodu

Fizik 500 Hz, kontrol 50 Hz: her kontrol kararı 10 fizik adımı boyunca sabit tutulur
(sıfırıncı derece tutma). Batarya akım sınırlayıcısı periyot başındaki ω ile çalışır (§8.7);
periyot içinde ω değiştiği için (ör. çarpışmada) akım öngörüden sapabilir. Bu yüzden batarya
akımı ihlali payla sayılır: 1 s kayan ortalaması sürekli sınırın 1,1 katını ya da 20 ms
ortalaması 2 katını (tepe sınırı) aşarsa.

### 16.3 Yakınsama testi (kontrol 9)

Referans Δt = 0,25 ms. Aynı manevra farklı Δt'lerle koşuldu; son konum ve batarya enerjisi
referansla karşılaştırıldı (V-ref):

| Δt | Düz + dönüş: konum | enerji | 20° yokuş: konum | enerji |
|---|---|---|---|---|
| 0,5 ms | 2,94 cm | %0,03 | 0,17 cm | %0,02 |
| 1 ms | 3,00 cm | %0,19 | 0,06 cm | %0,05 |
| **2 ms** | **3,02 cm** | **%0,24** | **0,04 cm** | **%0,12** |
| 4 ms | 12,9 cm | %0,33 | 0,51 cm | %0,24 |

- **Enerji yakınsıyor**; Δt = 2 ms'de %0,24 (tolerans %1).
- **Düz + dönüşte konum farkı ≈ 3 cm'de takılıyor** ve Δt küçülünce azalmıyor. Bu bir
  ayrıklaştırma hatası değil, kızaklı dönüşteki **yörünge duyarlılığıdır**: başta oluşan küçük
  bir yön farkı yol boyunca konum farkına dönüşür (≈ 6 m yolda %0,5). Tolerans 2 cm olduğu için
  kontrol geçmedi; Δt = 2 ms bilinçli olarak korundu.
- 4 ms'de konum hatası 12,9 cm'ye sıçrıyor: bu adım fazla kaba.

**Tekerlek hızı sabitken dönüş** (doğrulama B.3). Model −2,39 rad/s; MuJoCo Δt = 4; 2; 0,5;
0,125 ms'de −1,76; −1,98; −2,20; −2,31 rad/s, yani hata 0,63; 0,41; 0,19; 0,08. 2 ms'den
0,125 ms'ye (16 kat) hata 0,41'den 0,08'e iner. Hata ∝ Δt^p ise p = ln(0,41/0,08)/ln 16 ≈ 0,6:
birinci derecenin altında bir yakınsama. Yumuşak temas ve sürtünmenin pürüzsüz olmaması
beklenen nedendir.

**Neden önemli?** Δt hız ile doğruluk arasında bir takastır; 3 000 bölümlük bir koşuda Δt'yi
yarıya indirmek süreyi ikiye katlar. Ama evrim sayısal hataları da istismar edebilir. Bu yüzden
simülasyon NaN, akıl dışı hızı (> 1,5·v₀ + 2 m/s) ve 3 cm'den derin girişimi **anomali** sayar:
bölüm başarısız, kısıt ihlal edilmiş olur.

## 17. Varsayımlar ve sınırlar

| Varsayım | Sonucu | Gelecekte |
|---|---|---|
| Katalog varsayımsal | Sayılar gerçek ürüne aktarılamaz | Veri sayfalarıyla değiştir, doğrula |
| Bara gerilimi sabit 24 V | Şarj durumuyla gerilim düşüşü, batarya iç direnci yok | Gerilim–SoC eğrisi, iç direnç |
| Sargı endüktansı yok | Akım anında oturur; PWM dalgalanması yok | L/R zaman sabiti |
| Dişli verimi sabit, iki yönde simetrik | Fren torku az tahmin; yüke bağlı verim yok | Yön ve yük bağımlı verim |
| Geri kazanım yok | Yokuş aşağı enerji kazanılmaz (ihtiyatlı) | Rejeneratif sürücü |
| Yuvarlanma direnci statik yükle | Dinamik yük aktarımını izlemez | Titreşimsiz temas düzeyinde model |
| Tek μ (statik = kinetik) | Yapışma–kayma farkı yok | — |
| Rijit tekerlek, süspansiyon yok | Kızaklı dönüş modele bağlı (%13–41) | Esnek lastik, gerçek ölçüm |
| Statik devrilme yalnız tekerlek desteğiyle | Şasi taşmasında formül alt sınır | Bütün gövde kabuğunun dışbükey zarfı |
| Isıl model birinci dereceden, τ = 120 s | Sargı ve gövde ısısı ayrılmaz | İki kütleli ısıl model |
| Topoloji sabit (4 tekerlek, kızaklı) | Yapı evrimi yok | Değişken topoloji (Sims 1994) |
| K = 3 eğitim parkuru | Gürültülü uyum, parkur setine aşırı uyum | Daha çok parkur, ayrık değerlendirme |
| Kalabalık mesafesinde sabit amaç | AETHER o amacı atlar; özgün NSGA-II iki üyeye keyfi ∞ verir (§14.3) | — |

---

## Kaynaklar

*Bütün künyeler 2026-12-01'de Crossref kayıtları, yayıncı sayfaları, arXiv, EuDML ve Open
Library ile tek tek kontrol edildi. ⚠ işareti tam doğrulanamayan alanı gösterir. Tam
doğrulanamayan tek künye Deb ve Agrawal (1995): yayıncı sayfası cilt ve sayıyı veriyor, yıl ve
sayfa aralığını vermiyor.*

- Cheney, N., Bongard, J., SunSpiral, V. & Lipson, H. (2018). Scalable co-optimization of morphology and control in embodied machines. *J. R. Soc. Interface* 15(143): 20170937. doi:10.1098/rsif.2017.0937
- Das, I. & Dennis, J. E. (1997). A closer look at drawbacks of minimizing weighted sums of objectives for Pareto set generation in multicriteria optimization problems. *Structural Optimization* 14: 63–69. doi:10.1007/BF01197559
- Deb, K. (2000). An efficient constraint handling method for genetic algorithms. *Computer Methods in Applied Mechanics and Engineering* 186(2–4): 311–338. doi:10.1016/S0045-7825(99)00389-8
- Deb, K. (2001). *Multi-Objective Optimization Using Evolutionary Algorithms*. Wiley. ISBN 978-0-471-87339-6 (DOI yok; Open Library)
- Deb, K. & Agrawal, R. B. (1995). Simulated binary crossover for continuous search space. *Complex Systems* 9(2): 115–148. (DOI yok) ⚠ *doğrulanamadı: yıl ve sayfa. Yayıncı sayfası (complex-systems.com) yazarları, başlığı, cilt 9 ve sayı 2'yi doğruluyor; 1995 ve 115–148 atıf yapan bir makalenin Crossref kaynakça kaydından alındı (doi:10.1023/A:1006504901164).*
- Deb, K., Pratap, A., Agarwal, S. & Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Trans. Evolutionary Computation* 6(2): 182–197. doi:10.1109/4235.996017
- Featherstone, R. (2008). *Rigid Body Dynamics Algorithms*. Springer US. ISBN 978-0-387-74314-1, doi:10.1007/978-1-4899-7560-7
- Hughes, A. & Drury, B. (2019). *Electric Motors and Drives*, 5. baskı. Newnes (Elsevier). ISBN 978-0-08-102615-1. Bölüm "D.C. motors", s. 89–129, doi:10.1016/B978-0-08-102615-1.00003-9 *(§8 için genel başvuru)*
- Kozłowski, K. & Pazderski, D. (2004). Modeling and control of a 4-wheel skid-steering mobile robot. *Int. J. Applied Mathematics and Computer Science* 14(4): 477–496. (DOI yok; EuDML kaydı eudml.org/doc/207713)
- Lipson, H. & Pollack, J. B. (2000). Automatic design and manufacture of robotic lifeforms. *Nature* 406: 974–978. doi:10.1038/35023115
- Mandow, A., Martínez, J. L., Morales, J., Blanco, J. L., García-Cerezo, A. & González, J. (2007). Experimental kinematics for wheeled skid-steer mobile robots. *2007 IEEE/RSJ Int. Conf. on Intelligent Robots and Systems (IROS)*, 1222–1227. doi:10.1109/IROS.2007.4399139
- MuJoCo Documentation: *Computation*, *Modeling* ve *XML Reference* bölümleri. mujoco.readthedocs.io (erişim 2026-12-01). *(solref, solimp, impratio, refsafe, implicitfast ve sürtünme birleştirme kuralı için; web belgesi, DOI yok)*
- Pfeifer, R. & Bongard, J. (2006). *How the Body Shapes the Way We Think: A New View of Intelligence*. The MIT Press. ISBN 978-0-262-16239-5, doi:10.7551/mitpress/3585.001.0001
- Salimans, T., Ho, J., Chen, X., Sidor, S. & Sutskever, I. (2017). Evolution strategies as a scalable alternative to reinforcement learning. arXiv:1703.03864
- Sims, K. (1994a). Evolving virtual creatures. *Proc. 21st Annual Conf. on Computer Graphics and Interactive Techniques (SIGGRAPH '94)*, 15–22. ACM. doi:10.1145/192161.192167
- Sims, K. (1994b). Evolving 3D morphology and behavior by competition. *Artificial Life* 1(4): 353–372. doi:10.1162/artl.1994.1.4.353
- Todorov, E. (2014). Convex and analytically-invertible dynamics with contacts and constraints: Theory and implementation in MuJoCo. *2014 IEEE Int. Conf. on Robotics and Automation (ICRA)*, 6054–6061. doi:10.1109/ICRA.2014.6907751
- Todorov, E., Erez, T. & Tassa, Y. (2012). MuJoCo: A physics engine for model-based control. *2012 IEEE/RSJ Int. Conf. on Intelligent Robots and Systems (IROS)*, 5026–5033. doi:10.1109/IROS.2012.6386109
- Wong, J. Y. (2008). *Theory of Ground Vehicles*, 4. baskı. Wiley. ISBN 978-0-470-17038-0 (Open Library)
- Zitzler, E. & Thiele, L. (1999). Multiobjective evolutionary algorithms: a comparative case study and the strength Pareto approach. *IEEE Trans. Evolutionary Computation* 3(4): 257–271. doi:10.1109/4235.797969
