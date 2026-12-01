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

## V0.5 — Morphogenesis

### Kavramlar
- [ ] Rijit cisim, Newton–Euler; etkin kütle (tekerlek ve rotor ataleti G²J dahil) ([MATEMATIK_V05](MATEMATIK_V05.md))
- [ ] Paralel eksen teoremi; bileşenlerden bileşik atalet tensörü
- [ ] Ağırlık merkezi, destek çokgeni, statik devrilme tan θ = d/h; kayma mı devrilme mi önce gelir?
- [ ] Coulomb sürtünmesi, sürtünme konisi, çekiş sınırı, yük aktarımı (ivme ve eğimde)
- [ ] Diferansiyel ve kızaklı (skid-steer) sürüş; ICR genişlemesi
- [ ] Fırçalı DC motor: e = kω, i = (V − e)/R, τ = ki; stall, boşta hız, akım sınırı, dişli verimi
- [ ] Mekanik ve elektrik güç; bakır kaybı; J/m ve "yapay enerji avantajı" tuzağı
- [ ] Yumuşak temas simülasyonu (MuJoCo): neden ideal Coulomb'dan sapabilir, zaman adımı
- [ ] Pareto baskınlığı, hiperhacim; neden tek ağırlıklı skor yetmez
- [ ] NSGA-II: baskınlanmayan sıralama, kalabalık mesafesi, kısıtlı baskınlık; SBX
- [ ] Doğal seçilim ↔ yapay seçilim (V0.3–V0.4 ↔ V0.5)

### Laboratuvar notları — yanlışlar ve düzeltmeler (V0.5 geliştirmesi)

| # | Yanlış | Nasıl fark edildi | Ders |
|---|---|---|---|
| 1 | Koridor duvarları köşelerde yolu kapatıyordu | Kuşbakışı çizim: iç duvar uzantısı koridorun içine taşmıştı | Geometriyi sayıyla değil resimle de kontrol et |
| 2 | PyBullet'te robot geri gidiyordu | Dönüş yönünün işareti ters çıktı | Eksen ve tork işaretlerini her motorda ayrıca doğrula |
| 3 | İvmelenme analitiği %20 tuttu | Tepe hız birebir tutuyordu; fark yalnız kalkışta → çekiş sınırı ve yük aktarımı yoktu; robot 2 mm yukarıdan bırakılınca tekerlekler havada dönüyordu | Analitik referans da bir modeldir: hangi fiziği içermediğini yaz |
| 4 | Kayma açısı 4–9° erken ölçüldü | Tekerleği eklem sürtünmesiyle "kilitlemek" yumuşak kısıttı; tekerlek yavaşça döndü | Kilitli gerekiyorsa eklemi kaldır (rijit bağla) |
| 5 | Düz sürüşte dikey titreşim (normal kuvvet std 53 N) | condim 3 ↔ 6 karşılaştırması: MuJoCo'nun yuvarlanma sürtünmesi kısıtı | Yuvarlanma direncini eklem sürtünmesi olarak modelle |
| 6 | "MuJoCo sürtünmesi μg'nin %14 altında" | Kısa pencereli ivme mikro-zıplama yüzünden gürültülüydü; durma mesafesi Coulomb'a %0,4 uydu | Gürültülü anlık ölçüm yerine bütünleşik ölçüt (mesafe, enerji) kullan |
| 7 | Kızaklı dönüş Coulomb modelinden %13–41 yavaş | Bağımsız zaman alanı modeli yarı-statik çözümü doğruladı; Δt ve çözücü ayarı farkı değiştirmedi | Bütün kontroller geçmeyebilir; geçmeyeni sınırlama olarak açıkça yaz, sonuçlarda yorumunu sınırla |
| 8 | Optimizasyon hız sınırı olmadan 3–4 m/s'lik (ve onlarca m/s'ye çıkabilen) tasarımlar seçti | Pilotta süre ~2 s | Amaç fonksiyonu yazılmamış her mühendislik gereksinimini ihlal eder: güvenlik bir kısıt olarak yazılmalı |
| 9 | Koridorda 1 700 aday tek parkur geçemedi | Referans aynı parkurları geçiyordu → ölçüt kusuru: kuş uçuşu uzaklık kırık yolda yön vermiyor | Görevin ilerleme ölçütü görevin geometrisine uymalı |
| 10 | Başarılı tasarımların çoğu "batarya akımı" ihlaliyle elendi | Rastgele tasarım taraması: 27/33; sınırlayıcı periyot başında çalışıyor, çarpışmada 20 ms içinde akım aşılıyor | Kısıtın ölçütü fiziksel karşılığına (sürekli ve tepe akım) uymalı; kısıtlı baskınlık yanlış bir kısıtı acımasızca uygular |
| 11 | Seçim kuralı başarısız koşularda en düşük J/m'yi seçti | Pilot "en iyi" adayı hedeften en uzaklardan biriydi | Bağ (eşitlik) durumlarında kuralın ne yaptığını önceden düşün |
| 12 | Eğimde evrilen klasik tasarımlar düz zeminde geçerli başarı 0,00 | Ham başarı 1,00'dı; her bölümde hız 3 m/s | Açık çevrim kontrolde güvenlik sınırı gövde özelliğine dönüşür. Optimum kısıt sınırında oturur: marj ya da geri besleme gerekir |
| 13 | Standart değerlere yuvarlanınca geçerli başarı 0,84 → 0,41 | Tekerlek çapını birkaç mm, dişliyi birkaç % değiştirmek tasarımı hız sınırının üstüne ya da tekerlek çakışmasına itti | Optimizasyon toleransı bilmez; üretim toleransı tasarım sırasında hesaba katılmalı |
| 14 | Rastgele aramanın hiperhacmi 0 | Kod: hiperhacim "son popülasyon" üzerinden; rastgele aramanın popülasyonu yok | Bir ölçütü bütün kollar için aynı tanımla hesaplandığından emin ol |
| 15 | Dışa aktarma raporu çöktü | Hiç başarılı parkuru olmayan tasarımda süre `null` | Kenar durumları (hiç başarı yok, hiç ilerleme yok) için test yaz |
| 16 | Ön kayıtta "referans 30°'de düşer" öngörüsü | Referans 0–30°'nin hepsinde 1,00. Özgül tork 2,13 (tork sınırı uzakta); μ = 0,8'de kayma ~38,7°'de başlıyor (kontrol 6) | Öngörüyü yazmadan önce referansın fiziksel sınırını analitikle hesapla; doğrulama tablosu bunu zaten söylüyordu |
| 17 | Hat içindeki GPU ölçümü CUDA graph hatasıyla düştü | Prototipte çalışan temas tampon boyutları betiğe küçültülerek taşınmıştı | Ölçüm betiğini hatta koymadan önce bir kez kendisi olarak koş; prototipte çalışan parametreleri koru |

### Senin notların
> | Görev | Tahminim | Sonuç | Ne öğrendim |
> |---|---|---|---|
> | M1 Eğimde tork ve çekiş | | | |
> | M2 Ağırlık merkezi ve devrilme | | | |
> | M3 Pareto sıralama | | | |
> | B1 Tekerlek çapı ve basamak | | | |
> | B2 Batarya kapasitesi | | | |
> | B3 Dingil/iz oranı | | | |
