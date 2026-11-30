# AETHER — Araştırma Soruları

Her sürüm **bir ana araştırma sorusu** ile başlar. Hipotez ve kabul kriterleri
uygulamadan önce yazılır ([EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md)).

| Durum | Anlamı |
|---|---|
| ✅ cevaplandı | Önceden tanımlı ölçütlerle test edildi |
| 🟡 kısmen | Bazı ölçütler sağlandı ya da kanıt keşif düzeyinde |
| ❓ açık | Test edilmedi ya da sonuçsuz |
| 📝 taslak | Gelecek sürüm adayı; sürüm başında kesinleşecek |

---

## V0.1 — Origin of Life

**RQ0 (altyapı):** Deterministik, test edilmiş ve görselleştirilebilir bir yapay
yaşam simülasyonu kurulabilir mi? → ✅ 66 test; bit düzeyinde tekrar üretilebilir.

V0.1'de **gözlenen** (önceden sorulmamış) olgular:

- Kendiliğinden taşıma kapasitesi: popülasyon 30'dan başlayıp ~14–18'de dengeleniyor.
- Doymuş canlıların yemesiyle besin enerjisinin ~%47'si boşa gidiyor.
  Bu olgu V0.2'nin sorusunu doğurdu.

## V0.2 — The First Brain

**RQ1:** Canlılar, açıkça "yalnızca açken beslen" kuralı verilmeden, deneyim
yoluyla enerji israfını azaltmayı öğrenebilir mi?

→ 🟡 **Nitelikli evet** ([V0.2_RAPOR.md](V0.2_RAPOR.md)). Önceden tanımlı 4
ölçütün 3'ü sağlandı. 3 bağımsız eğitimin 3'ü de israfı anlamlı biçimde azalttı;
2'sinde enerjiye bağlı bir kısıtlama ortaya çıktı.

| Alt soru | Durum | Bulgu / sonraki adım |
|---|---|---|
| RQ1a: Kısıtlama hangi kanaldan? | ✅ (keşif analizi) | "Ye" nöronu değil, dönüş: hedef açı kayması |
| RQ1b: Sonuç tutarlı mı? | ❓ | 3 çalıştırma, 3 farklı strateji. Daha fazla çalıştırma gerekli (V0.2 görev S3) |
| RQ1c: Hayatta kalma kazancı kısıtlamadan mı, yavaşlıktan mı? | ❓ | Karıştırıcı etken. Yavaş Logic kontrol deneyi (görev S1) |
| RQ1d: Fitness tavanı israf baskısını kaldırıyor mu? | 🟡 (keşif) | 900 s ince ayar israfı yarıya indirdi; hayatta kalma farkı anlamlı değil |
| RQ1e: Girdi kodlaması öğrenmeyi etkiler mi? | ❓ (sonuçsuz) | n = 2, varyans büyük; teori afin eşdeğerliği öngörüyor |
| RQ1f: θ* = 1 − e/E_max israfsız eşik mi? | ✅ | Eşik taraması doğruladı; hayatta kalma optimumu θ ≈ 0,75–0,8 |

## V0.3 — Genesis 📝

Adaylar (sürüm başında birine indirgenecek):

- **RQ2 (önerilen ana soru):** Klon popülasyon yerine bireysel genetik çeşitlilik
  ve doğal seçilim olduğunda, açlık kısıtlaması yine evrimleşir mi, yoksa bir
  "ortak mallar trajedisi" (bencil yeme) mi baskın çıkar?
  *Gerekçe:* V0.2'nin klon/grup fitness varsayımını doğrudan test eder.
- RQ2b: Mutasyon oranı ile çevresel değişkenlik arasında, popülasyonun hayatta
  kalmasını en çoklayan bir denge var mı?
- RQ2c: Çaprazlama, yalnızca mutasyona göre uyum hızını değiştirir mi?

## V0.4 — Civilization 📝

- RQ3: İletişimin enerji maliyeti varken besin sinyalleri kendiliğinden
  evrimleşir mi ve grubun hayatta kalmasını artırır mı?
- RQ3b: Kısa süreli hafıza, dar görüşlü (120°) canlıların arama verimini artırır mı?
- RQ3c: Kaynak kıtlığı arttıkça paylaşım mı, rekabet mi seçilir?

## V0.5 — Morphogenesis 📝

- RQ4: Beyin ve gövdenin birlikte evrimi, sabit gövdeyle evrime göre daha iyi bir
  (hız × enerji × algı) Pareto cephesi üretir mi?
- RQ4b: Farklı arazilerde farklı morfolojiler (tür ayrışması) ortaya çıkar mı?

## V0.6 — Embodiment 📝

- RQ5: Domain randomization ile eğitilen bir politika, sensör gürültüsü ve gecikme
  altında simülasyon ile gerçek arasındaki performans farkını ne kadar kapatır?
  (SIL → HIL → fiziksel; fiziksel adım yalnızca açık onayla.)
