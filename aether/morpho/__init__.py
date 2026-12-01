"""AETHER V0.5 — Morphogenesis: gövde (morfoloji) ve kontrolcünün birlikte tasarımı.

Bu alt paket V0.1–V0.4 ekosisteminden BAĞIMSIZDIR. Fizik motoru MuJoCo'dur
(docs/V0.5_TEKNIK_KARAR.md §2). Mühendislik hedeflerine göre yapılan seçim
**yapay seçilimdir**; V0.3–V0.4'teki doğal seçilimle (ekolojiden doğan üreme
başarısı) karıştırılmaz.

Modüller:
    catalog     varsayımsal bileşen kataloğu (motor, dişli, batarya, sensör, malzeme)
    genome      morfoloji genomu: genler, kod çözme, mutasyon, çaprazlama, soy
    body        genomdan fiziksel robot: bileşenler, kütle, ağırlık merkezi, atalet, kısıtlar
    motor       DC motor + dişli kutusu modeli, enerji muhasebesi
    mjcf        fiziksel robottan MuJoCo modeli
    worlds      test dünyaları ve parkurlar (A düz, B engebeli, C eğim, D koridor)
    control     kontrolcüler (sinir ağı, klasik), ortak giriş/çıkış anlamı
    sim         bölüm (episode) koşucusu ve ölçütler
    pareto      Pareto baskınlığı, baskınlanmayan sıralama, kalabalık mesafesi, hiperhacim
    optim       NSGA-II, OpenAI-ES sarmalayıcısı, rastgele arama, eşit bütçe
    export      dışa aktarma (JSON, MJCF, URDF taslağı, STL, BOM, rapor)
"""
