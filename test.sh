#!/usr/bin/env bash
# Birim testleri:  ./test.sh   (ek pytest argümanları geçirilebilir: ./test.sh -k physics -v)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ -x .venv/bin/python ] || { echo "Önce ./run.sh ile ortamı kur."; exit 1; }
SDL_VIDEODRIVER=dummy exec .venv/bin/python -m pytest "$@"
