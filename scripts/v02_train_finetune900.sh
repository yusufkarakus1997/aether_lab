#!/usr/bin/env bash
# V0.2 KEŞİF DENEYİ (sonradan eklendi, önceden kayıtlı değil):
# Tavan etkisi hipotezi — 300 s eğitimde F ≈ 0.99 olduğu için fitness yeme kısıtlamasını
# ödüllendiremiyor olabilir. s0 şampiyonu 900 s ufukla 20 nesil ince ayarlanır.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
.venv/bin/python -m aether train --run-seed 10 --generations 20 --horizon 900 --encoding proximity \
    --init runs/train/proximity_s0/champion.npz --out runs/train/finetune900_s0 2>&1 | tee runs/train/finetune900_s0.log
