# AETHER — Öğrenme Günlüğü

Bu günlük senin. Her sürümde üç bölüm var:

1. **Kavramlar:** o sürümde karşılaşılan matematik ve algoritmalar. Kendi
   cümlelerinle açıklayabildiğinde işaretle.
2. **Laboratuvar notları:** yanlış çıkan tahminler, hatalar ve düzeltmeler.
   Bunlar çoğu zaman başarılardan daha öğreticidir.
3. **Senin notların:** soruların, sezgilerin, denediklerin.

Görevler: [V0.2_GOREVLER.md](V0.2_GOREVLER.md).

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
