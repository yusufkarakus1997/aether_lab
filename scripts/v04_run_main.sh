#!/usr/bin/env bash
# V0.4 ana deneyleri (V0.4_TEKNIK_KARAR §5–§6'da sabitlenen koşullar). Süre: ~5 saat (16 iş parçacığı).
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
mkdir -p results/v0.4
# §2 doğrulama (V0.3 Deney E, ortalama hız eşleştirmesi) — ~10 dk
[ -f results/v0.4/E_validation/result.json ] || .venv/bin/python scripts/v04_e_validation.py 2>&1 | tee results/v0.4/E_validation_log.txt
# Ana koşullar: yaşlanma, A, B, C, D, F — 17 koşul × 30 seed × 7200 s (+ koşu sonu fork kolları)
./run.sh civ --exp main --seeds 30 --duration 7200 --out results/v0.4/main 2>&1 | tee results/v0.4/main_log.txt
# Deney E: bedavacı istilası (FULL, 7200 s evrim + 1 800 s izleme)
./run.sh civ --invasion --conditions FULL --seeds 30 --duration 7200 --invaders 5 --follow 1800 --out results/v0.4/E 2>&1 | tee results/v0.4/E_log.txt
# Deney E, sonradan temiz ölçütle yeniden koşu (aynı seed'ler; ön kayıtlı ölçüt birebir tekrar etmeli)
./run.sh civ --invasion --conditions FULL --seeds 30 --duration 7200 --invaders 5 --follow 1800 --out results/v0.4/E_clean 2>&1 | tee results/v0.4/E_clean_log.txt
# Keşif S: çevre senaryoları (10 seed)
./run.sh civ --exp S --seeds 10 --duration 7200 --out results/v0.4/S 2>&1 | tee results/v0.4/S_log.txt
