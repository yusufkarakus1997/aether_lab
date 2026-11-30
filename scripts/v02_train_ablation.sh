#!/usr/bin/env bash
# V0.2 girdi kodlaması ablasyonu: 3 alternatif kodlama × 2 çalıştırma × 20 nesil.
# Karşılaştırma için proximity çalıştırmalarının (s0, s1) ilk 20 nesli kullanılır.
# Süre: ~5 dk/çalıştırma (8 çekirdek).
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
for enc in distance masked degrees; do
    for s in 0 1; do
        .venv/bin/python -m aether train --run-seed "$s" --generations 20 --encoding "$enc" \
            --out "runs/train/${enc}_s$s" 2>&1 | tee "runs/train/${enc}_s$s.log"
    done
done
