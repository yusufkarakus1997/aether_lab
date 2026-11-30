#!/usr/bin/env bash
# V0.2 nihai karşılaştırmalar (30 TEST seed'i, 900 s).
#  1) Doğrulayıcı (önceden tanımlı): Instinct, Logic(θ=0.75), 3 çalıştırmanın şampiyonları
#  2) Keşif (sonradan eklendi): s1 son nesil, 900 s ince ayar
#  3) Yoklama: seçilen model + s0/s1/s2 şampiyonları (10 test seed'i, 900 s)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
M=models
./run.sh compare --out results/v0.2/compare \
    --neural neural-s0=$M/neural_v02_s0.npz --neural neural-s1=$M/neural_v02_s1.npz --neural neural-s2=$M/neural_v02_s2.npz
if [ -f $M/neural_v02_ft900.npz ]; then
    ./run.sh compare --out results/v0.2/exploratory \
        --neural s0=$M/neural_v02_s0.npz --neural ft900-son=$M/neural_v02_ft900.npz --neural s1-son=$M/neural_v02_s1_final.npz
fi
.venv/bin/python -m aether.experiments.probe --seeds 10 --steps 27000 --out results/v0.2/probe \
    --model neural-s0=$M/neural_v02_s0.npz --model neural-s1=$M/neural_v02_s1.npz --model neural-s2=$M/neural_v02_s2.npz
