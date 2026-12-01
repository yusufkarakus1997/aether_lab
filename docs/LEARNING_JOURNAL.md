# AETHER — Öğrenme Günlüğü

Bu günlük senin. Her sürümde üç bölüm var:

1. **Kavramlar:** o sürümde karşılaşılan matematik ve algoritmalar. Kendi
   cümlelerinle açıklayabildiğinde işaretle.
2. **Laboratuvar notları:** yanlış çıkan tahminler, hatalar ve düzeltmeler.
   Bunlar çoğu zaman başarılardan daha öğreticidir.
3. **Senin notların:** soruların, sezgilerin, denediklerin.

Görevler: [V0.2](V0.2_GOREVLER.md) · [V0.3](V0.3_GOREVLER.md) · [V0.4](V0.4_GOREVLER.md).

---

## V0.1 — Origin of Life

### Kavramlar
- [ ] Açık ve yarı-örtük Euler; kararlılık koşulu `|1 − kΔt| < 1` ([MATEMATIK §1](MATEMATIK.md))
- [ ] Sabit Δt neden determinizmin ön koşulu? Kayan nokta neden birleşmeli değil?
- [ ] Holonomik olmayan kısıt; minimum dönüş yarıçapı `r = v/ω` (§2)
- [ ] `atan2(u×d, u·d)` ile işaretli açı; yansıma `u' = u − 2(u·n)n` (§3)
- [ ] Ornstein–Uhlenbeck süreci; neden `√Δt`? Durağan varyans türetmesi (§5.3)
- [ ] Konum tabanlı çarpışma; Jacobi ve Gauss–Seidel (§6)
- [ ] Hareket maliyetinin v² ile artması ve ekonomik hız `√(c₀/c₁)` (§7)
- [ ] Poisson süreci; ortalama = varyans; monomoleküler ve lojistik büyüme (§8)
- [ ] PRNG, SeedSequence, ortak rastgele sayılar (§9)
- [ ] Kaplan–Meier ve sansürleme (§10)

### Laboratuvar notları
- **Kendiliğinden ortaya çıkan davranış:** taşıma kapasitesi (~14–18 canlı)
  koda yazılmadı, kuralların etkileşiminden çıktı.
- **Dolaylı ölçümün riski:** %47 israf ilk olarak "brüt − harcanan" farkından
  çıkarıldı. Doğruydu, ama V0.2'de doğrudan ölçmeden kesin sayılmamalıydı.
  *Ders:* bir olguyu ölçmek için onu doğrudan kaydeden bir enstrüman (defter) kur.

### Senin notların
> *(boş — kendi açıklamalarını, sorularını buraya yaz)*

---

## V0.2 — The First Brain

### Kavramlar
- [ ] Enerji korunum denklemi ve "eksi bakiye" terimi D ([MATEMATIK_V02 §1](MATEMATIK_V02.md))
- [ ] İsrafsız eşik θ* = 1 − e/E_max ve "israfsız ≠ en iyi hayatta kalma" (§2)
- [ ] MLP ileri yayılımı, tanh doygunluğu, LeCun başlatması (§3)
- [ ] Girdi kodlaması: afin eşdeğerlik teoremi, temsil ve optimizasyon farkı (§4)
- [ ] ES gradyanı: log-olabilirlik hilesi ve REINFORCE akrabalığı (§5.3)
- [ ] Zıt çiftler neden varyansı düşürür? (Taylor açılımı, §5.4)
- [ ] Sıra dönüşümü ve Adam'ın yanlılık düzeltmesi (§5.5–5.6)
- [ ] RMST = ∫S(t)dt (kuyruk formülü, §6.1)
- [ ] Grup seçilimi, Hamilton kuralı, ortak mallar ikilemi (§6.3)
- [ ] Student-t GA, Bessel düzeltmesi, eşleştirilmiş karşılaştırma (§7)
- [ ] Ön kayıt; doğrulayıcı ve keşif analizi farkı ([EXPERIMENT_PROTOCOL](EXPERIMENT_PROTOCOL.md))
- [ ] Tavan etkisi: ölçüt doyunca seçilim baskısı kaybolur

### Laboratuvar notları — yanlışlar ve düzeltmeler

| # | Ne oldu | Nasıl fark edildi | Ders |
|---|---|---|---|
| 1 | Yoklama kodu yeme anındaki enerjiyi **adım sonundan** okuyordu; yiyenler +25 kaymış görünecekti | Kod okunurken | Ölçüm anı ile karar anı aynı olmalı |
| 2 | "distance kodlamasında algısal örtüşme var, proximity'de yok" diye yazıldı | Matematik yazılırken | İki kodlama afin eşdeğer. Önce temsil gücünü kanıtla, sonra iddia et |
| 3 | Tek bir açıdaki yoklama "tok canlı besinden **uzaklaşıyor**" diye yorumlandı | Inspector ekran görüntüsü çelişti (besin sağda, dönüş sağa) | Tek bir kesit yanıltır; parametreyi tara (hedef açı α*) |
| 4 | "Derece kodlaması belirgin şekilde kötü öğrenir" öngörüsü | Ablasyon | Çürüdü. Kötü koşulluluk bazı yönlerde keşfi hızlandırabilir |
| 5 | Önceden tanımlı ölçüt 3b ("ye nöronu kapanır") sağlanmadı | Yoklama | Mekanizma farklı çıkabilir; ölçütü değiştirme, farkı raporla |
| 6 | Fitness'ın tavana vuracağı (F ≈ 1) tasarımda öngörülmedi | Öğrenme eğrileri | Ölçütün dinamik aralığını pilotla kontrol et |
| 7 | Şampiyon seçimi tavanda gürültüye yakın; s1'in son nesli daha iyiydi | Keşif karşılaştırması | Tavandaki seçimlere ikincil ölçüt gerekir |
| 8 | İş kuyruğu `pgrep -f` ile kilitlendi; bekleyiciler birbirinin komut satırını gördü | İnce ayar hiç başlamadı | Süreç beklerken PID kullan, metin eşleme değil |
| 9 | Tüm ağlar yavaş hareket etmeyi öğrendi; hayatta kalma kazancında bu bir karıştırıcı | Davranış istatistikleri | Kollar arasında birden fazla şey değişiyorsa kontrol deneyi tasarla |

### Senin notların
> **Görev günlüğü:** her görevi bitirince tarihini, tahminini ve sonucunu yaz.
>
> | Görev | Tahminim | Sonuç | Ne öğrendim |
> |---|---|---|---|
> | M1 ES gradyanı | | | |
> | M2 Eşleştirilmiş GA | | | |
> | M3 RMST | | | |
> | B1 Yavaş Logic | | | |
> | B2 θ* tahmini | | | |
> | B3 Çok modluluk | | | |

---

## V0.3 — Genesis

### Kavramlar
- [ ] Bernoulli ve binom; beklenen mutasyon sayısı p·G ([MATEMATIK_V03 §1](MATEMATIK_V03.md))
- [ ] Gauss gürültüsü ve E|Δ|² = G·p·σ²; nötr sürüklenme = rastgele yürüyüş (§2)
- [ ] Price denklemi: seçilim terimi Cov(w, z)/w̄ (§3)
- [ ] Doğal ve yapay seçilim farkı (§4)
- [ ] Shannon entropisi ve etkin soy sayısı e^H (§6)
- [ ] RMS genom mesafesi = √(2·iz(Cov)) (§7)
- [ ] ESS, Hamilton kuralı, replikatör dinamiği (§8)
- [ ] Genotip, fenotip, tepki normu (§9)

### Senin notların
> | Görev | Tahminim | Sonuç | Ne öğrendim |
> |---|---|---|---|
> | M1 Mutasyon | | | |
> | M2 Çeşitlilik | | | |
> | M3 Soy ağacı | | | |
> | B1 Yavru enerjisi | | | |
> | B2 Birleşme (coalescence) | | | |
> | B3 Logic eşiği | | | |

---

## V0.4 — Civilization

### Kavramlar
- [ ] Elman RNN; tanh ile sınırlı durum; hafıza ≠ kalıtım ([MATEMATIK_V04](MATEMATIK_V04.md))
- [ ] Markov, MDP, POMDP; inanç durumu; tepkisel ve hafızalı politika
- [ ] Entropi, ortak ve koşullu entropi; karşılıklı bilgi; Miller–Madow; G-testi
- [ ] Karşılıklı bilgi ≠ faydalı bilgi: karıştırma kontrolü neden gerekli?
- [ ] Mahkûm ikilemi; ESS; replikatör dinamiği; istila analizi
- [ ] Hamilton kuralı, akrabalık, eşleşme (assortment); varsayımları ve sınırları
- [ ] Tekrarlanan oyunlar; geleceğin gölgesi; kısasa kısas
- [ ] Graf: yoğunluk, karşılıklılık, modülerlik, Louvain; boş modeller
- [ ] Gompertz yaşlanması; adım olasılığı q = 1 − e^{−ΔH}
- [ ] Ortak rastgele sayılar ve "fork" müdahalesi

### Laboratuvar notları — yanlışlar ve düzeltmeler (V0.4 geliştirmesi)

| # | Yanlış | Nasıl fark edildi | Ders |
|---|---|---|---|
| 1 | KD-ağacı yolu "eşit değil" göründü | Adım adım karşılaştırınca fark yoktu: `np.array_equal(NaN, NaN)` yanlış döner | Ölüm zamanı gibi NaN'lı dizilerde `equal_nan=True` |
| 2 | Bekleme betiği hemen bitti / hiç bitmedi | `$!` setsid'in PID'iydi; `pgrep -f` kendi komut satırını buldu (V0.2 #8'in tekrarı!) | Süreci gerçek PID ile bekle |
| 3 | "‖h‖ < 1" testi kırmızı | float64'te tanh(20) tam olarak 1,0 | Sınırlar için ≤ kullan, sayısal doygunluğu hesaba kat |
| 4 | Karşılıklılık kendine kenarları paydaya katıyordu | Görev M3 testini referans çözümle doğrularken | Tanımdaki i ≠ j'yi kodda da yaz; görev testleri referans kodu da test eder |
| 5 | Pilotta "kanalı kesmek beslenmeyi düşürüyor" → iletişim faydalı? | Aynı düşüş bilgisiz (karıştırılmış) popülasyonda da vardı | Girdiyi sıfırlamak dağılım dışı bir müdahaledir. Bilgiyi test etmek için dağılımı koruyan karıştırma kullan |
| 6 | Paylaşım ile yavru sayısı pozitif ilişkili göründü | Oranlarla (ömre bölünce) ilişki negatif çıktı | Uzun yaşayan her şeyi daha çok yapar: ömür karıştırıcısı |
| 7 | Deney E'de "5 bireyin soyu" önceden doğmuş yavruları da sayıyordu (başlangıç payı 5/N değil 0,29) | Nötr işaretli soyun ortalaması nötr beklentinin çok üstündeydi | Bir ölçütün sıfır noktasını (t = 0 değerini) her zaman kontrol et |
| 8 | Düzeltilmiş ölçüt iki kez daha yanlıştı (torunları ve ata–torun çiftlerini karıştırdı) | Bedavacı kolunda "yeni soy = bedavacı türü sayısı" doğrulaması tutmadı | Tanımı bağımsız ikinci bir yoldan sayıp karşılaştır (çapraz doğrulama) |

### Senin notların
> | Görev | Tahminim | Sonuç | Ne öğrendim |
> |---|---|---|---|
> | M1 RNN ileri geçişi | | | |
> | M2 Karşılıklı bilgi | | | |
> | M3 Karşılıklılık | | | |
> | B1 Sinyal maliyeti | | | |
> | B2 Gürültülü çağrı | | | |
> | B3 η ve akrabalık | | | |
