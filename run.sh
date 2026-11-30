#!/usr/bin/env bash
# AETHER başlatıcı. İlk çalıştırmada proje venv'ini kurar.
#   ./run.sh                 görsel simülasyon (seed 42)
#   ./run.sh --seed 7        farklı deney
#   ./run.sh --headless --steps 9000 --csv runs/deney.csv
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

if [ ! -x .venv/bin/python ]; then
    echo "[aether] .venv oluşturuluyor (sistem paketleri görünür: numpy, torch, pytest)…"
    python3 -m venv --system-site-packages .venv
    .venv/bin/python -m pip install --quiet --upgrade pip
    .venv/bin/python -m pip install --quiet -r requirements.txt
fi
exec .venv/bin/python -m aether "$@"
