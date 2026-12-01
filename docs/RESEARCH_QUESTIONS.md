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
| RQ1c: Hayatta kalma kazancı kısıtlamadan mı, yavaşlıktan mı? | ✅ (V0.3 Deney E) | Çoğunlukla kısıtlamadan (~%59), yavaşlıktan ~%29 |
| RQ1d: Fitness tavanı israf baskısını kaldırıyor mu? | 🟡 (keşif) | 900 s ince ayar israfı yarıya indirdi; hayatta kalma farkı anlamlı değil |
| RQ1e: Girdi kodlaması öğrenmeyi etkiler mi? | ❓ (sonuçsuz) | n = 2, varyans büyük; teori afin eşdeğerliği öngörüyor |
| RQ1f: θ* = 1 − e/E_max israfsız eşik mi? | ✅ | Eşik taraması doğruladı; hayatta kalma optimumu θ ≈ 0,75–0,8 |

## V0.3 — Genesis

**RQ2:** Bütün canlılar ortak bir ağ yerine bireysel genomlara ve doğal
seçilime sahip olduğunda enerji kısıtlama stratejileri korunur mu, yoksa
bencil beslenme mi baskın hale gelir? Ön kayıt:
[V0.3_TEKNIK_KARAR.md](V0.3_TEKNIK_KARAR.md), cevap: [V0.3_RAPOR.md](V0.3_RAPOR.md).

| Alt soru | Durum | Bulgu |
|---|---|---|
| RQ2 (H1): kısıtlama korunuyor mu? | ✅ | Hayır. Önceden kayıtlı kural "bencil beslenme baskın hale geldi" dedi (ΔRI −0,12, israf +1,1 puan). Aşınma yavaş (2 saatte RI'nın ~¼'ü) ve mutasyondan çok seçilimden |
| SQ1: Seçilim israfı azaltır mı? | ✅ | Başlangıca bağlı: s2'den artırıyor, rastgele başlangıçtan azaltıyor |
| SQ2: Üreme ve hayatta kalma | ✅ | Bireyler arasında pozitif (ρ ≈ 0,7), popülasyonlar arasında negatif (hızlı yaşam döngüsü) |
| SQ3: Kıtlık farklı strateji seçer mi? | 🟡 | Hız ve kısıtlama: evet. Yok oluş: hiç gözlenmedi |
| SQ4: Mutasyon ve çeşitlilik | ✅ | Genotip çeşitliliği monoton artıyor; soy çeşitliliği azalıyor |
| SQ5: Hızlı mı, yavaş mı? | ✅ (ters yönde) | V0.2 dünyasında kazancın ~%29'u yavaşlıktan, ~%59'u kısıtlamadan. Rekabette hızlılar kazanıyor |
| RQ1c (V0.2'den): kazanç kısıtlamadan mı, yavaşlıktan mı? | ✅ | Deney E: çoğunlukla kısıtlamadan |
| RQ2c: Çaprazlama uyum hızını değiştirir mi? | ❓ | Uygulanmadı (yalnızca eşeysiz üreme) |
| Kısıtlama uzun vadede tamamen kaybolur mu? | ❓ | 2 saatte denge görülmedi; daha uzun koşular gerekli |

## V0.4 — Civilization

**RQ3:** Bireysel doğal seçilim altında iletişim, hafıza ve enerji paylaşımı
kapasitesi, sürdürülebilir iş birliğinin ortaya çıkmasına yardımcı olabilir mi?
Ön kayıt: [V0.4_TEKNIK_KARAR.md](V0.4_TEKNIK_KARAR.md), cevap: [V0.4_RAPOR.md](V0.4_RAPOR.md).

| Alt soru | Durum | Bulgu |
|---|---|---|
| RQ3 (ana) | ✅ (hayır, bu kurguda) | Paylaşma eğilimi seçilimle %81 aşındı; sinyaller alıcıya nedensel bilgi taşımadı; tam V0.4 popülasyonu V0.3'ten küçük |
| İletişim avantaj sağlıyor mu? | ✅ (hayır) | Bilgili − karıştırılmış kanal RMST farkı yok; kanalın kendisi −18 s RMST |
| Sinyaller bilgi taşıyor mu? | ✅ (kısmen) | Gönderici durumu hakkında ~0,1 bit (kanal kapalıyken de); alıcıya nedensel değer 0. Sabit anlamlı kontrolde +%5,9 |
| Hafıza arama verimini artırıyor mu? | 🟡 | RNN mimarisi +%4,8 (parametreden bağımsız); bireysel geçmişin nedensel katkısı gösterilemedi |
| Paylaşım hangi şartlarda evrimleşiyor? | ✅ (hiçbirinde, denenenlerde) | η 0,9 / 0,5, yakın / rastgele doğum, iletişimli / iletişimsiz, RNN |
| Birey–popülasyon çatışması azalıyor mu? | ✅ (hayır) | Paylaşım ne bireye ne popülasyona yarıyor; V0.4 popülasyonu daha küçük |
| Akraba yakınlığı iş birliğini destekliyor mu? | ✅ (hayır) | Yakınlığı bozmak aşınmayı değiştirmedi |
| Bedavacılar ortaya çıkıyor / üstün geliyor mu? | ✅ (hayır, bu koşulda) | Sokulan bedavacılar nötr kontrolden farklı yayılmadı; paylaşım zaten tabandaydı |
| Farklı kaynak dağılımları, farklı sosyal davranış? | 🟡 (keşif, 10 seed) | SPI her çevrede düştü; yamalarda paylaşım miktarı kalabalık yüzünden 2,4 kat (eğilim değil) |
| Paylaşımı mümkün kılacak koşullar (partner seçimi, akraba işareti, itibar) | ❓ | Uygulanmadı; V0.5'e değil, ayrı bir araştırma sorusu |

## V0.5 — Morphogenesis 📝

- RQ4: Beyin ve gövdenin birlikte evrimi, sabit gövdeyle evrime göre daha iyi bir
  (hız × enerji × algı) Pareto cephesi üretir mi?
- RQ4b: Farklı arazilerde farklı morfolojiler (tür ayrışması) ortaya çıkar mı?

## V0.6 — Embodiment 📝

- RQ5: Domain randomization ile eğitilen bir politika, sensör gürültüsü ve gecikme
  altında simülasyon ile gerçek arasındaki performans farkını ne kadar kapatır?
  (SIL → HIL → fiziksel; fiziksel adım yalnızca açık onayla.)
