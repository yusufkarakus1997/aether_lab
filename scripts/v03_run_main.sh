#!/usr/bin/env bash
# V0.3 ana deneyleri (Ek A'da sabitlenen koşullar) + keşif koşuları. Süre: ~2,5 saat (16 iş parçacığı; ölçülen 8 726 s).
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
.venv/bin/python scripts/v03_exp_e.py 2>&1 | tee results/v0.3/E_log.txt
./run.sh evolve --exp main --seeds 30 --duration 7200 --out results/v0.3/main 2>&1 | tee results/v0.3/main_log.txt
./run.sh evolve --conditions K-60 A-v K-240 --seeds 15 --duration 7200 --out results/v0.3/capacity 2>&1 | tee results/v0.3/capacity_log.txt
./run.sh evolve --conditions P-yama A-v --seeds 10 --duration 7200 --out results/v0.3/patches 2>&1 | tee results/v0.3/patches_log.txt
# Keşif (önceden kayıtlı değil): fiziksel genler açık, üç besin düzeyi
./run.sh evolve --exp T --seeds 10 --duration 7200 --baseline T-orta --out results/v0.3/traits 2>&1 | tee results/v0.3/traits_log.txt
# Keşif: kapasitenin bağlayıcı olduğu durum (λ = 5, kapasite 60) — C-yuksek ile eşleştirilmiş
./run.sh evolve --conditions K-60-bol C-yuksek --seeds 15 --duration 7200 --baseline C-yuksek --out results/v0.3/capacity_binding 2>&1 | tee results/v0.3/capacity_binding_log.txt
