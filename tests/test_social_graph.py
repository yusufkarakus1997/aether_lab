"""Sosyal ağ ölçümleri ve karşılıklı bilgi: elle hesaplanmış örnekler."""

import math

import numpy as np
import pytest

from aether.social_graph import (
    communities,
    density,
    flow_decomposition,
    mutual_information,
    proximity_null,
    reciprocity_binary,
    reciprocity_weighted,
    same_group_fraction,
    undirected,
)


def test_reciprocity():
    assert reciprocity_weighted({(1, 2): 5.0, (2, 1): 5.0}) == pytest.approx(1.0)
    assert reciprocity_weighted({(1, 2): 5.0}) == pytest.approx(0.0)
    # 1→2: 6, 2→1: 2  ⇒ karşılıklı 2·2 = 4, toplam 8 ⇒ 0,5
    assert reciprocity_weighted({(1, 2): 6.0, (2, 1): 2.0}) == pytest.approx(0.5)
    assert reciprocity_binary({(1, 2): 1.0, (2, 1): 1.0, (1, 3): 1.0}) == pytest.approx(2 / 3)
    d = flow_decomposition({(1, 2): 6.0, (2, 1): 2.0, (3, 4): 1.0})
    assert d == {"total": 9.0, "reciprocated": 4.0, "unreciprocated": 5.0}
    assert math.isnan(reciprocity_weighted({}))


def test_density_and_undirected():
    u = undirected({(1, 2): 1.0, (2, 1): 2.0, (2, 3): 1.0, (3, 3): 9.0})
    assert u == {(1, 2): 3.0, (2, 3): 1.0}
    assert density(u, 4) == pytest.approx(2 / 6)


def test_communities_two_cliques():
    e = {}
    for grp in ((0, 1, 2, 3), (10, 11, 12, 13)):
        for i in grp:
            for j in grp:
                if i < j:
                    e[(i, j)] = 5.0
    e[(3, 10)] = 0.1
    comms, Q = communities(e, seed=0)
    assert sorted(map(tuple, comms)) == [(0, 1, 2, 3), (10, 11, 12, 13)]
    assert Q > 0.4


def test_proximity_null_allocates_giving_by_contact_time():
    share = {(1, 2): 10.0}
    contact = {(1, 2): 3.0, (1, 3): 1.0}
    assert proximity_null(share, contact) == {(1, 2): 7.5, (1, 3): 2.5}
    assert same_group_fraction({(1, 2): 3.0, (1, 3): 1.0}, {1: "a", 2: "a", 3: "b"}.get) == pytest.approx(0.75)


def test_mutual_information_known_values():
    ind = np.outer([0.5, 0.5], [0.25, 0.75]) * 4000
    assert mutual_information(ind)["mi_bits"] == pytest.approx(0.0, abs=1e-12)
    ident = np.diag([1000.0, 1000.0, 1000.0, 1000.0])
    r = mutual_information(ident, correction=False)
    assert r["mi_bits"] == pytest.approx(2.0)  # X = Y, 4 eşit olası durum → H = 2 bit
    assert r["p_value"] < 1e-10
    # Miller–Madow düzeltmesi pozitif yanlılığı azaltır
    rng = np.random.default_rng(0)
    x, y = rng.integers(0, 4, 300), rng.integers(0, 4, 300)
    J = np.zeros((4, 4))
    np.add.at(J, (x, y), 1)
    assert mutual_information(J)["mi_bits"] <= mutual_information(J, correction=False)["mi_bits"]


def test_self_loops_are_ignored():
    assert reciprocity_weighted({(1, 2): 3.0, (2, 1): 1.0, (5, 5): 100.0}) == pytest.approx(0.5)
    assert flow_decomposition({(1, 2): 3.0, (5, 5): 9.0})["total"] == 3.0
