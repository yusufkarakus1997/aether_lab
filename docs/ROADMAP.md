# AETHER — Ana Araştırma Programı ve Yol Haritası

AETHER; yapay yaşam, evrimsel hesaplama, çoklu ajan öğrenmesi, evrimsel
robotik ve Sim2Real araştırmalarını tek bir deney platformunda birleştiren
kişisel bir araştırma laboratuvarı. Amaç yalnızca yazılım üretmek değil;
mühendislik, matematik ve bilimsel araştırma yeteneklerini geliştirmek.

## Durum

| Sürüm | Ad | Durum | Kanıt |
|---|---|---|---|
| V0.1 | Origin of Life | ✅ tamamlandı | `git tag v0.1`, [V0.1_RAPOR.md](V0.1_RAPOR.md) |
| V0.2 | The First Brain | ✅ tamamlandı | `git tag v0.2`, [V0.2_RAPOR.md](V0.2_RAPOR.md), 130 test |
| V0.3 | Genesis | ✅ tamamlandı | `git tag v0.3`, [V0.3_RAPOR.md](V0.3_RAPOR.md), 173 test |
| V0.4 | Civilization | ✅ tamamlandı | `git tag v0.4` (`cb659c1`), [V0.4_RAPOR.md](V0.4_RAPOR.md), 278 test |
| V0.5 | Morphogenesis | 🟡 tamamlandı, kullanıcı değerlendirmesi bekleniyor (commit yok) | [V0.5_RAPOR.md](V0.5_RAPOR.md), [V0.5_FIZIK_DOGRULAMA.md](V0.5_FIZIK_DOGRULAMA.md) |
| V0.6 | Embodiment | ⏸ | — |

## Sürümler

### V0.1 — Origin of Life ✅
- Deterministik 2B dünya: tek tekerlek kinematiği, yarı-örtük Euler, çarpışmalar.
- Enerji, metabolizma, besin (doyumlu Poisson), görüş konisi algısı.
- Kural tabanlı beyin, Kaplan–Meier, Pygame arayüzü.
- 66 test. Baseline bit düzeyinde korunuyor (`tests/test_v01_regression.py`).

### V0.2 — The First Brain ✅
- InstinctBrain, LogicBrain, NeuralBrain (ortak `act()` arayüzü).
- Enerji muhasebesi; israfın doğrudan ölçümü.
- OpenAI-ES ile öğrenme; eğitim, doğrulama ve test seed ayrımı.
- Brain Inspector; 30 seed'lik karşılaştırmalı deneyler.

### V0.3 — Genesis
- Genom veri yapısı, genetik aktarım.
- Mutasyon ve isteğe bağlı çaprazlama.
- Enerji maliyetli üreme, doğal seçilim.
- Nesil ve soy ağacı takibi, genetik çeşitlilik ölçümleri.
- Farklı çevrelerde adaptasyon deneyleri.

### V0.4 — Civilization
- Sınırlı ajan iletişim kanalları; besin ve tehlike sinyalleri.
- Kısa ve uzun süreli hafıza.
- Kaynak rekabeti ve paylaşımı, kendiliğinden grup oluşumu.
- Çoklu ajan öğrenmesi; iş birliği ve rekabet deneyleri.
- İletişimin enerji ve bant genişliği maliyetleri.

### V0.5 — Morphogenesis
- Genetik olarak kodlanmış fiziksel morfoloji: gövde, motor, tekerlek, sensör.
- Beyin ve gövdenin birlikte evrimleşmesi; fiziksel uygulanabilirlik kısıtları.
- Çok amaçlı optimizasyon; farklı arazilere adaptasyon.
- Evrimleşen tasarımların dışa aktarılması; fizik motoru değerlendirmesi.
- *Uygulandı (V0.5):* MuJoCo 3.17 ile bağımsız robot tasarım modülü (`aether/morpho/`), sabit
  topoloji (4 tekerlekli kızaklı sürüş). Değişken tekerlek sayısı, Ackermann direksiyon ve eklemli
  yapılar sonraki ayrı alt deneylere bırakıldı. Kızaklı dönüş fiziği kısmen doğrulandı
  (V0.5_FIZIK_DOGRULAMA B.3); V0.6'dan önce gerçek ölçümle karşılaştırılmalı.

### V0.6 — Embodiment
- Öğrenilmiş politikaların dışa aktarılması; Gazebo ve ROS 2 adaptörleri.
- Domain randomization; sensör gürültüsü, gecikme, model belirsizliği.
- SIL ve HIL doğrulaması.
- Jetson Orin Nano ve Raspberry Pi 5 üzerinde inference.
- Bağımsız donanım güvenlik katmanı.
- **Fiziksel robot deneyleri yalnızca açık kullanıcı onayıyla.**

## Geliştirme kuralları

1. Sürümler sırayla geliştirilir; hepsi tek seferde uygulanmaz.
2. Her sürümün başında araştırma hipotezi tanımlanır ([RESEARCH_QUESTIONS.md](RESEARCH_QUESTIONS.md)).
3. Kabul kriterleri uygulamadan **önce** yazılır ([EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md) §2).
4. Önceki sürümlerin testleri ve deney sonuçları korunur.
5. Deneyler deterministik ve yeniden üretilebilir tasarlanır.
6. Başarısız deneyler gizlenmez.
7. Öğrenme, evrim ve iş birliği gibi özellikler ölçülmeden başarılı ilan edilmez.
8. Gereksiz bağımlılık ve mimari karmaşıklıktan kaçınılır.
9. Kullanıcının diğer projelerine ve sistem ortamına dokunulmaz.
10. Remote push, donanım erişimi ve fiziksel robot hareketi için açık onay alınır.
11. Bir sürüm bitince sonrakine otomatik geçilmez.

## Sürüm kapısı (bir sürüm "bitti" sayılmadan önce)

- [ ] Hipotez ve kabul kriterleri uygulamadan önce yazıldı
- [ ] Önceki sürümlerin tüm testleri değiştirilmeden geçiyor
- [ ] Yeni özelliklerin birim ve entegrasyon testleri var
- [ ] Determinizm testi var (aynı seed → aynı sonuç)
- [ ] Deney raporu: önceden tanımlı ve keşif analizleri ayrı, başarısızlıklar dahil
- [ ] Teknik karar kaydı: alternatifler ve seçim nedenleri
- [ ] Matematik belgesi; varsayımlar ve sınırlar
- [ ] Öğrenme görevleri: 3 mühendislik problemi + 3 bilimsel deney
- [ ] CHANGELOG ve LEARNING_JOURNAL güncellendi
- [ ] Kullanıcı onayıyla yerel commit ve tag

## Sürüm başına belge seti

| Belge | Açıklama |
|---|---|
| `docs/V0.x_TEKNIK_KARAR.md` | Hipotez, alternatifler, seçim, önceden tanımlı kabul kriterleri |
| `docs/V0.x_RAPOR.md` | Deney raporu |
| `docs/MATEMATIK*.md` | Matematiksel temeller, varsayımlar, sınırlar |
| `docs/V0.x_GOREVLER.md` + `exercises/v0x/` | Öğrenme görevleri |
| `results/v0.x/` | Ham sonuçlar ve grafikler (commit edilir) |
| `scripts/v0x_*.sh / .py` | Sonuçları birebir yeniden üreten betikler |
