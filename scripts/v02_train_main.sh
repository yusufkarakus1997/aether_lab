#!/usr/bin/env bash
# V0.2 ana eğitimleri: proximity kodlaması, 3 bağımsız çalıştırma (run seed 0, 1, 2).
# Süre: ~15 dk/çalıştırma (8 çekirdek). Çıktılar runs/train/ altına yazılır.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
for s in 0 1 2; do
    .venv/bin/python -m aether train --run-seed "$s" --generations 60 --encoding proximity \
        --out "runs/train/proximity_s$s" 2>&1 | tee "runs/train/proximity_s$s.log"
done
