#!/usr/bin/env bash
# V0.5 ana deneyler (ön kayıt: docs/V0.5_TEKNIK_KARAR.md §9). Yarıda kalırsa yeniden çalıştır: biten koşular atlanır,
# yarım koşular runs/v05_ckpt'teki checkpoint'ten devam eder.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
PY=.venv/bin/python
W=${WORKERS:-14}
$PY -u -m aether.experiments.morph_batch --exp main --workers "$W" 2>&1 | tee -a results/v0.5/main_log.txt
$PY -u -m aether.experiments.morph_batch --exp slopes --workers "$W" 2>&1 | tee -a results/v0.5/slopes_log.txt
$PY -u scripts/v05_physics_validation.py 2>&1 | tail -3
$PY -u scripts/v05_performance.py 2>&1 | tee results/v0.5/performance_log.txt
$PY -u scripts/v05_analysis.py 2>&1 | tee results/v0.5/analysis_log.txt
