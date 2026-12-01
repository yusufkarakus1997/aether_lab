# AETHER — Deney Protokolü

Her sürümün deneyleri bu protokole uyar. Amaç: sonuçların **yanlılıktan arınmış,
yeniden üretilebilir ve dürüst** raporlanması.

## 1. Deney türleri

| Tür | Tanım | Raporda |
|---|---|---|
| **Doğrulayıcı** (confirmatory) | Hipotezi, ölçütü ve analizi koşmadan önce yazılmış deney | Ana sonuç; karar bu deneylere dayanır |
| **Keşif** (exploratory) | Sonuçları gördükten sonra eklenen deney ya da analiz | "Keşif (sonradan eklendi)" etiketiyle; yeni hipotez üretir, kanıt sayılmaz |
| **Pilot** | Süre, bütçe ya da hata kontrolü | Test seed'leri **kullanılmaz** |

## 2. Ön kayıt (deneyi koşmadan önce)

`docs/V0.x_TEKNIK_KARAR.md` dosyasına şunlar yazılır:

1. **Hipotez:** test edilebilir, yanlışlanabilir bir cümle.
2. **Birincil ölçüt(ler):** tam tanım ve birim.
3. **Kabul kriterleri:** sayısal eşikler. Örnek: "eşleştirilmiş farkın %95 GA'sı
   tamamen < 0" ya da "RMST GA alt sınırı > −10 s".
4. **Örneklem:** seed sayısı ve hangi seed kümesi.
5. **Analiz planı:** hangi test, hangi karşılaştırma, model nasıl seçilecek.
6. **Olası sonuçların yorumu:** "yalnızca 1 sağlanırsa …" gibi.

Sonuçlar görüldükten sonra bu bölüm **değiştirilmez**. Düzeltme ya da yorum,
altına tarihli bir "sonradan not" olarak eklenir.

## 3. Seed kümeleri (rezerve aralıklar)

| Küme | Aralık | Kullanım | Sürüm |
|---|---|---|---|
| Golden | 0, 7, 42 | V0.1 bit-düzeyinde regresyon | V0.1 |
| V0.1 yeniden ölçüm | 200–219 | İsrafın bağımsız ölçümü | V0.2 |
| Test | 10 000–10 029 | Yalnızca nihai karşılaştırma | V0.2 |
| Tarama | 20 000–20 019 | Parametre taramaları (ör. Logic θ) | V0.2 |
| Doğrulama | 500 000–500 005 | Model / şampiyon seçimi | V0.2 |
| Eğitim | [1 000 000, 2 000 000) | Her nesilde yeni çekiliş | V0.2 |
| Kullanıcı deneyleri | 40 000–40 999 | Öğrenme görevleri (B1–B3 vb.) | V0.2+ |
| V0.3 test | 30 000–30 029 | Ana evrim deneyleri A–E, kapasite, keşif | V0.3 |
| V0.3 pilot | 31 000–31 009 | Süre seçimi, k* kalibrasyonu | V0.3 |
| V0.3 görev testleri | 40 900–40 901 | exercises/v03 testleri | V0.3 |
| V0.4 test | 32 000–32 029 | Ana deneyler (yaşlanma, A–F), keşif S (ilk 10) | V0.4 |
| V0.4 E doğrulaması | 32 100–32 129 | V0.3 Deney E'nin ortalama hız eşleştirmesiyle tekrarı | V0.4 |
| V0.4 pilot | 33 000–33 009 | Süre/örneklem seçimi, performans | V0.4 |
| Kullanıcı (V0.4) | 41 000–41 899 | V0.4 görevleri B1–B3 | V0.4 |
| V0.4 görev ve birim testleri | 41 900–41 916 | exercises/v04 ve tests/ | V0.4 |
| V0.5 ana | 70 000–70 007 | Optimizasyon koşu seed'leri (8 bağımsız tekrar; eğim taraması ilk 6) | V0.5 |
| V0.5 pilot | 79 000–79 001 | Bütçe, algoritma (ES ↔ NSGA-II), görev tanımı kontrolü | V0.5 |
| V0.5 klasik kontrolcü ayarı | 999 | Klasik kontrolcünün tek seferlik ayarı (eğitim parkurları) | V0.5 |
| V0.5 değerlendirme parkurları | 60 000–63 999 | Ayrık değerlendirme parkurları; hiçbir eğitimde kullanılmaz | V0.5 |
| V0.5 eğitim parkurları | 100 000 + 100·koşu + i | Koşuya özgü eğitim parkurları (aynı koşu seed'ini paylaşan kollar ortak) | V0.5 |
| Kullanıcı (V0.5) | 71 000–71 899 | V0.5 görevleri B1–B3 | V0.5 |
| V0.5 görev ve birim testleri | 71 900–71 909; 41 905–41 906 | exercises/v05; tests/test_aging_v05.py | V0.5 |

**Kurallar:**

- Test seed'leri model seçimi, hiperparametre ayarı ya da pilot için
  kullanılmaz. Bu kural `aether/learning/seeds.py` içinde kod ve testlerle
  zorlanıyor.
- Yeni bir sürüm yeni bir test kümesi rezerve eder. Eski kümeler eski
  sonuçların yeniden üretimi için korunur.

## 4. İstatistik

| Konu | Kural |
|---|---|
| Örneklem | Doğrulayıcı karşılaştırmalarda ≥ 20, varsayılan 30 seed |
| Raporlanacaklar | Ortalama, standart sapma (n − 1), %95 GA (Student t) |
| Karşılaştırma | Aynı seed'lerde **eşleştirilmiş** fark ve onun GA'sı |
| Anlamlılık | GA sıfırı içermiyorsa (eşleştirilmiş t-testi, p < 0,05 ile eşdeğer) |
| Etki büyüklüğü | Anlamlılık tek başına yetmez; farkın büyüklüğü ve birimi yazılır |
| Çoklu karşılaştırma | Çok kol varsa birincil karşılaştırma önceden seçilir; diğerleri "ikincil" ya da "keşif" |
| Eğitim çalıştırmaları | Stokastik bir öğrenme yöntemi ≥ 3 bağımsız çalıştırma ile; hepsi raporlanır, yalnızca en iyisi değil |
| Popülasyon içi veriler | Aynı koşudaki bireyler bağımsız sayılmaz. Koşu içi bir ilişki (ör. Spearman ρ) önce her koşuda hesaplanır, sonra koşular üzerinden özetlenir |
| Oranlar | Yok oluş gibi oranlar için Wilson %95 GA |
| Etki büyüklüğü | Eşleştirilmiş farklarda d_z = d̄/s_d |
| Tavan ve taban etkileri | Ölçüt doyuyorsa (ör. F ≈ 1) açıkça not edilir |
| Nedensel müdahale (V0.4) | Evrimleşmiş bir yeteneğin katkısı, koşu sonundaki dünyanın kopyasında ölçülür (ortak rastgele sayılar). Bir girdiyi SIFIRLAMAK dağılım dışı bir müdahaledir. Bilgi ya da hafıza testi için dağılımı koruyan **karıştırma** kolu kullanılır |
| Kontrollü koşu ve sandbox (V0.4) | Bilimsel koşular müdahale kabul etmez (`mode="controlled"`). Arayüz koşuları sandbox'tır ve `runs/sandbox/` altına kaydedilir; rapora girmez |
| Davranış kavramları (V0.4) | "Topluluk", "lider", "aile", "medeniyet" gibi kelimeler ancak operasyonel tanım + boş modele karşı ölçüm varsa kullanılır |
| Yeni ölçütlerin bağımsız kontrolü (V0.5) | Her yeni ölçüt için ölçütten bağımsız bir sayım ya da analitik durum testi yazılır (V0.4 Deney E dersi; HATA_KAYDI H-04-E) |
| Optimizasyon tekrarları (V0.5) | İstatistik birimi bağımsız optimizasyon koşusudur. Aynı koşudan çıkan adaylar bağımsız sayılmaz; her koşudan yalnız ön kayıtlı kuralla seçilen tasarım değerlendirilir |
| Eşit bütçe (V0.5) | Karşılaştırılan optimizasyon kolları aynı simülasyon bütçesini (bölüm sayısı) alır; statik kontrol (fizik yok) bütçe harcamaz ve bu açıkça yazılır |
| Eğitim/değerlendirme ayrımı (V0.5) | Seçilen tasarımın başarısı yalnız ayrık değerlendirme parkurlarında raporlanır; eğitim skoru yalnız öğrenme eğrisidir |
| Yapay seçilim terimi (V0.5) | Mühendislik amaç fonksiyonuyla yapılan seçim "yapay seçilim / evrimsel optimizasyon" diye adlandırılır; doğal seçilimle karıştırılmaz |
| Fizik doğrulaması (V0.5) | Fiziksel bir simülatörle tasarım optimizasyonundan önce analitik doğrulama protokolü ve toleranslar ölçümden önce yazılır; başarısız kontrol varsa sonuçlar "doğrulanmış tasarım" olarak sunulmaz |

## 5. Determinizm ve yeniden üretim

- Tüm rastgelelik `SeedSequence` alt akışlarından gelir (ARCHITECTURE §5).
- Her raporun sayıları `scripts/` altındaki betiklerle birebir üretilir.
- Rapora kütüphane sürümleri yazılır (NumPy, Python). Bit düzeyinde eşitlik
  aynı makine ve aynı sürümler için garanti edilir.
- Ara çıktılar `runs/` (git dışı), raporun dayandığı sonuçlar `results/v0.x/` (git içi).

## 6. Başarısızlıklar ve çürüyen hipotezler

- Başarısız ya da sonuçsuz deneyler raporda kalır. Örnek: V0.2 ablasyonu sonuçsuz,
  "degrees kötü öğrenir" öngörüsü çürüdü.
- Yanlış çıkan yorumlar düzeltilir ve düzeltme görünür kalır. Örnek: V0.2'deki
  "besinden uzaklaşma" yorumu "hedef açı kayması" olarak düzeltildi.
- Bunlar [LEARNING_JOURNAL.md](LEARNING_JOURNAL.md) dosyasına da işlenir.

## 7. Rapor şablonu (`docs/V0.x_RAPOR.md`)

1. Özet: soru, kısa cevap, ana sayılar, nitelendirmeler.
2. Önceki sürümün korunması (testler, regresyon).
3. Yöntem (kısa) ve karar kaydına bağlantı.
4. Sonuçlar: önce doğrulayıcı, sonra keşif.
5. Önceden tanımlı ölçütler tablosu (✅ / ❌).
6. Araştırma sorusunun cevabı.
7. Mühendislik doğrulaması.
8. Bilinen eksikler ve geçerlilik tehditleri.
9. Kullanıcı deneyleri ve parametreler.
10. Yeniden üretim komutları.

## 8. Onay gerektiren işlemler

| İşlem | Kural |
|---|---|
| Remote push | Yalnızca açık kullanıcı onayıyla |
| Yerel commit ve tag | Kullanıcı istediğinde ya da onayladığında |
| Donanım erişimi (seri port, kamera, GPIO, motor sürücüsü) | Açık onay |
| Fiziksel robot hareketi | Açık onay + bağımsız güvenlik katmanı + acil durdurma hazır |
| Sistem paketleri, global pip | Yapılmaz; yalnızca proje `.venv`'i |

## 9. Doğrulayıcı bir deneyi koşmadan önce kontrol listesi

- [ ] Hipotez ve kabul kriterleri karar kaydına yazıldı
- [ ] Seed kümesi seçildi; test kümesi pilotta kullanılmadı
- [ ] Ölçüt kodu birim testli (ör. defter kapanışı)
- [ ] Betik, sonuçları `results/v0.x/` altına yazıyor
- [ ] Beklenen süre ölçüldü (pilot)
- [ ] Karşılaştırma kolları eşdeğer başlangıç koşullarında
