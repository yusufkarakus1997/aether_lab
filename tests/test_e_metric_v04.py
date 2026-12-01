"""V0.4 Deney E ölçüm hatasının kalıcı kaydı (docs/HATA_KAYDI.md, H-04-E).

Soru: "Bedavacıya çevrilen 5 bireyin soyu yayılıyor mu?" Doğru ölçüt yalnızca
müdahaleden SONRA (t > t_pick) doğan yavrular üzerinden inen canlıları saymalı;
müdahale anında zaten var olan yavrular (ve onların torunları) dönüşümden etkilenmez.

Aşağıdaki her örnek, uygulama sırasında yapılmış bir yanlış tanımı yakalar:
  ön kayıtlı  : soy zincirinde işaretli biri var mı?      → önceden doğmuş yavruları sayar
  1. deneme   : t_pick'ten sonra doğmuş mu?               → önceden doğmuş yavrunun torunlarını sayar
  2. deneme   : zincirdeki İLK işaretliye bak, ≥ t_pick   → iç içe işaretlileri ve müdahale adımında doğanları yanlış sayar
Doğru tanım: aether.experiments.civ_batch._new_lineage.
"""

import json
from pathlib import Path

import pytest

from aether.experiments.civ_batch import _new_lineage

T = 100.0  # t_pick
M, M2 = 10, 20  # işaretli bireyler


def _pre_registered(chain, marked):
    return bool(marked.intersection(chain))


def _attempt1(chain, marked, birth):
    return _pre_registered(chain, marked) and (chain[-1] in marked or birth[chain[-1]] > T)


def _attempt2(chain, marked, birth):
    for k, i in enumerate(chain):
        if i in marked:
            return k == len(chain) - 1 or birth[chain[k + 1]] >= T
    return False


BIRTH = {1: 0.0, M: 10.0, 11: 50.0, 12: 150.0, 13: 120.0, M2: 60.0, 21: 130.0, 14: T}

# (zincir kurucu → canlı, beklenen, açıklama)
CASES = [
    ([1, M], True, "işaretli bireyin kendisi"),
    ([1, M, 13], True, "müdahaleden sonra doğan yavru"),
    ([1, M, 11], False, "müdahaleden önce doğmuş yavru (ön kayıtlı ölçüt bunu saydı)"),
    ([1, M, 11, 12], False, "önceden doğmuş yavrunun sonradan doğan torunu (1. deneme bunu saydı)"),
    ([1, M, M2, 21], True, "işaretli birinin önceden doğmuş yavrusu da işaretli; onun yeni yavrusu (2. deneme kaçırdı)"),
    ([1, M, 14], False, "müdahale adımında doğan yavru dönüşümden önce doğdu (2. deneme ≥ ile saydı)"),
    ([1, 11], False, "işaretli olmayan soy"),
]


@pytest.mark.parametrize("chain,expected,why", CASES)
def test_new_lineage_definition(chain, expected, why):
    assert _new_lineage(chain, {M, M2}, BIRTH, T) is expected, why


def test_each_wrong_definition_is_caught():
    marked = {M, M2}
    wrong = {
        "ön kayıtlı": lambda c: _pre_registered(c, marked),
        "1. deneme": lambda c: _attempt1(c, marked, BIRTH),
        "2. deneme": lambda c: _attempt2(c, marked, BIRTH),
    }
    for name, f in wrong.items():
        assert any(f(c) != e for c, e, _ in CASES), f"{name} tanımı hiçbir örnekte ayrışmıyor"


def test_recorded_v04_results_cross_validate():
    """Kayıtlı V0.4 sonucu: bedavacı kolunda temiz ölçüt (n_new) = bedavacı türü sayımı (n_kind), her örnekte."""
    p = Path(__file__).resolve().parents[1] / "results/v0.4/E_clean/invasion.json"
    if not p.exists():
        pytest.skip("results/v0.4/E_clean yok")
    runs = json.loads(p.read_text())["runs"]
    n = 0
    for r in runs:
        for row in r["arms"]["cheater"]["traj"]:
            assert row[3] == row[4], (r["seed"], row)
            n += 1
    assert len(runs) == 30 and n > 30 * 25
