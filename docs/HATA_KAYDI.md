# Hata ve Düzeltme Kaydı

Bu belge, yayımlanmış sonuçları etkileyen ya da etkileyebilecek **ölçüm, uygulama
ve belgeleme hatalarının** kalıcı kaydıdır. Raporlar sürüm anının fotoğrafıdır.
Bu kayıt ise sürümler boyunca güncellenir.

Bir kayıt silinmez. Durumu değişirse yeni satır eklenir.

| Kimlik | Sürüm | Konu | Sonuçlara etkisi | Durum |
|---|---|---|---|---|
| [H-03-E](#h-03-e) | V0.3 | Deney E'de hız eşleştirmesi ön kayıttan farklı uygulandı | Nitel sonuç değişmedi; katkı oranları aralık olarak güncellendi | Kapandı (V0.4 doğrulaması) |
| [H-04-E](#h-04-e) | V0.4 | Deney E ölçütü önceden doğmuş yavruları saydı | Ön kayıtlı ve temiz ölçüt ikisi de sonuçsuz | Kapandı (temiz ölçüt + regresyon testi) |
| [H-04-AG](#h-04-ag) | V0.4 | Yaşlanma riski bir adım kayık uygulandı | Göreli ~1,7·10⁻⁴; ihmal edilebilir | Düzeltildi (model "v0.5"); eski mod korunuyor |
| [H-04-RC](#h-04-rc) | V0.4 | Karşılıklılık ölçüsü kendine kenarları paydaya kattı | Paylaşım grafiğinde kendine kenar oluşamaz; etki yok | Kapandı (V0.4 sırasında) |
| [H-04-C4](#h-04-c4) | V0.4 | Karar kuralı C4'ün yönü hipotezle tutarsız yazıldı | Sonuç olduğu gibi raporlandı | Kapandı (belgelendi) |
| [H-04-KAY](#h-04-kay) | V0.4 | MATEMATIK_V04 künyeleri hafızadan derlendi | Belgeleme | V0.5'te doğrulandı (aşağıda) |

---

## H-03-E

**V0.3 Deney E: hız eşleştirmesi.** Ön kayıt, yavaş kolların **ortalama hızını**
neural-s2'ninkine eşitlemeyi söylüyordu. Uygulama ise **hareket maliyetini**
(c₁⟨v²⟩) eşitledi. ⟨v²⟩ = ⟨v⟩² + Var(v) olduğundan ikisi farklı ölçek katsayısı verir.

- **Nasıl bulundu:** V0.3 raporunun gözden geçirilmesi (V0.4 §0).
- **Doğrulama:** V0.4'te iki eşleştirme yeni seed'lerde (32 100–32 129)
  aynı anda koşuldu (`scripts/v04_e_validation.py`, `results/v0.4/E_validation/`).
- **Sonuç:** Nitel sonuç sağlam: kısıtlamanın katkısı yavaşlığınkinden büyük
  (+85,5 ve +84,4 s). Katkı oranları kesin değer değil, aralık olarak
  raporlanmalı: yavaşlık %29,5–31,1, kısıtlama %56,9–58,8, artık %10,0–13,6
  (V0.4_RAPOR §2).

## H-04-E

**V0.4 Deney E: bedavacı soyunun payı.** Soru şuydu: rastgele seçilen 5 bireyi
kalıtsal bedavacıya çevirince bu soy popülasyonda yayılıyor mu? Doğru ölçüt yalnızca
müdahaleden **sonra** doğan yavrular üzerinden inen canlıları sayar. Müdahale anında
zaten var olan yavrular dönüşümden etkilenmez; onları saymak etkiyi seyreltir.

| Tanım | Ne sayar | Hata |
|---|---|---|
| Ön kayıtlı uygulama (`n_m`) | Soy zincirinde işaretli biri olan her canlı | Önceden doğmuş yavruları ve torunlarını da sayar. Başlangıç payı 5/N ≈ 0,15 olmalıyken ~0,29 |
| 1. düzeltme denemesi | İşaretli soydan ve t_pick'ten sonra doğmuş | Önceden doğmuş bir yavrunun sonradan doğan torununu sayar |
| 2. düzeltme denemesi | Zincirdeki **ilk** işaretlinin ardından gelen yavru ≥ t_pick | İşaretli bir bireyin işaretli yavrusu üzerinden inen yeni soyu kaçırır; müdahale adımında doğanları sayar |
| **Doğru tanım** (`_new_lineage`) | Zincirdeki **herhangi** bir işaretli için: zincir orada bitiyor ya da ondan sonraki ilk yavru **> t_pick** doğmuş | — |

- **Nasıl bulundu:** E koşusunun sonuçlarında başlangıç payının (~0,29) 5/N'den büyük olması. Doğru
  tanım, bağımsız bir sayımla **çapraz doğrulandı**: bedavacı kolunda temiz ölçüt,
  bedavacı türündeki canlı sayısına eşit olmalı (tür yalnızca yeni yavrulara
  kalıtılır). 30 koşunun bütün örneklerinde eşit.
- **Sonuçlara etkisi:** Ön kayıtlı E1 olduğu gibi raporlandı: −0,131
  [−0,308, +0,047], sonuçsuz. Temiz ölçüt (sonradan eklendi) aynı seed'lerle yeniden
  koşuldu (`results/v0.4/E_clean/`): −0,041 [−0,219, +0,137], sonuçsuz. Ön
  kayıtlı ölçüt yeniden koşuda birebir tekrarladı.
- **Kalıcı test:** `tests/test_e_metric_v04.py`. Her yanlış tanımı ayrı bir örnekle
  yakalar ve kayıtlı sonuçlarda çapraz doğrulamayı yeniden kontrol eder.
- **Ders:** Soy ölçütleri müdahale anının **zaman sınırını** açıkça içermeli ve
  ölçütten bağımsız bir sayımla doğrulanmalı. V0.5'ten itibaren her yeni ölçüt
  için bir bağımsız sayım ya da analitik durum testi yazılır
  (EXPERIMENT_PROTOCOL, yöntem kuralları).

## H-04-AG

**V0.4 yaşlanma: bir adım kayma.** Risk aralığının başlangıç yaşı adım sayacı
artırıldıktan **sonra** ölçülüyordu: a = t_k − t_doğum. Birey o adımda aslında
[a − Δt, a) yaşını yaşar. Sonuçlar:

- Yeni doğanın ilk aralığı [0, Δt) hiç uygulanmıyordu.
- Her aralık bir adım kayıyordu: S_v0.4(a) = exp(−(H(a + Δt) − H(Δt))).

Göreli etki: tehlike oranı e^{βΔt} − 1 ≈ 1,7·10⁻⁴ (β = 1/200 s⁻¹, Δt = 1/30 s).
V0.4 sonuçlarının hiçbirini değiştirecek büyüklükte değil.

- **Düzeltme (V0.5):** `AgingConfig.model = "v0.5"`: yaş adım **başındaki**
  zamandan ölçülür, a = (k − 1)·Δt − t_doğum (`aether/aging.py::step_ages`).
  Ayrık süreç S(a)'yı adım sınırlarında tam üretir.
- **Eski mod:** varsayılan `model = "v0.4"`. V0.4 deneyleri, checkpoint'leri ve
  testleri bit düzeyinde aynı kalır. Rastgele sayı tüketimi iki modda aynıdır.
- **Testler:** `tests/test_aging_v05.py`:
  - kapalı form;
  - iki modun hayatta kalma çarpımı (v0.5 → S(kΔt), v0.4 → kayık form);
  - dünya düzeyinde ilk adım yaşı (v0.5'te 0, v0.4'te Δt);
  - yeni doğanın ilk adımı;
  - aynı rastgele sayı akışı.
- **Yeni deneyler** yaşlanma açıksa `model="v0.5"` kullanmalı.

## H-04-RC

`reciprocity_weighted` ve `flow_decomposition` kendine kenarları paydaya katıyordu.
V0.4 ana koşuları sırasında düzeltildi; test eklendi. Paylaşım grafiğinde kendine
kenar oluşamadığı için (`sharing.py` kendine aktarımı engeller) sonuçlar değişmedi.

## H-04-C4

V0.4 ön kaydında C4 kuralı "> 0 ⇒ verenler daha çok üretiyor" diye yazıldı;
H0-koop hipotezi ise tersini öngörüyordu. Tutarsızlık yazımdaydı. Sonuç
(−0,058 [−0,087, −0,030]) olduğu gibi "ters yönde anlamlı" diye raporlandı.

## H-04-KAY

MATEMATIK_V04'ün kaynak listesi hafızadan derlenmişti ve belgede bu not vardı. V0.5'te
(2026-12-01) her künye Crossref DOI kayıtları, yayıncı sayfaları ve Open Library ile
kontrol edildi.

- 28 künyeden 27'si doğruydu.
- **Düzeltilen:** Singh, Jaakkola & Jordan 1994. Yayın yeri ve sayfalar eksikti:
  *Machine Learning Proceedings 1994*, 284–292.
- **Eklenen:** Hamilton 1970 (*Nature* 228: 1218–1220). Metinde atıflıydı, listede yoktu.
- **Tamamlanan:** Gompertz 1825 (tam başlık), Hamilton 1964 (I ve II ayrı sayfa
  aralıkları), Miller 1955 (yayıncı).
- **Kısmen doğrulanan:** Miller 1955'in sayfa aralığı (95–100) kitabın kendisinden
  değil, onu atıflayan bir makalenin kaynakçasından doğrulandı; listede ⚠ ile işaretli.
- Metin içi iddiaların hiçbiri atıflanan çalışmayla çelişmiyor.
- MATEMATIK.md'deki Müller ve ark. 2007 atfı doğrulandı ve tam künye eklendi.
- Önceki MATEMATIK belgelerinde (V0.1–V0.3) başka künye yok; yalnızca yöntem adları
  (Kaplan–Meier, Price, Wilson aralığı) geçiyor.
- V0.5'ten itibaren yeni belgelerdeki künyeler yazılırken doğrulanır.
