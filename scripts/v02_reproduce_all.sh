#!/usr/bin/env bash
# V0.2 raporundaki TÜM sonuçları sırayla yeniden üretir (~2 saat, 8 çekirdek).
# Aynı makine + aynı kütüphane sürümlerinde sonuçlar bit düzeyinde aynıdır.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
./scripts/v02_train_main.sh            # 3 × 60 nesil (~45 dk)
./scripts/v02_train_finetune900.sh     # keşif: 900 s ince ayar (~20 dk)
./scripts/v02_train_ablation.sh        # kodlama ablasyonu (~30 dk)
# Modeller: doğrulama F'si en yüksek şampiyon → models/neural_v02.npz
.venv/bin/python - <<'PY'
import json, shutil
from aether.brain.neural import load_model
best = max(range(3), key=lambda s: (load_model(f"runs/train/proximity_s{s}/champion.npz")["meta"]["val_fitness"], -s))
for s in range(3):
    shutil.copy(f"runs/train/proximity_s{s}/champion.npz", f"models/neural_v02_s{s}.npz")
shutil.copy(f"runs/train/proximity_s{best}/champion.npz", "models/neural_v02.npz")
shutil.copy("runs/train/proximity_s1/final.npz", "models/neural_v02_s1_final.npz")
shutil.copy("runs/train/finetune900_s0/final.npz", "models/neural_v02_ft900.npz")  # son nesil (keşif)
print("seçilen model: s%d" % best)
PY
.venv/bin/python scripts/v02_logic_sweep.py
./scripts/v02_compare.sh
.venv/bin/python scripts/v02_figures.py
