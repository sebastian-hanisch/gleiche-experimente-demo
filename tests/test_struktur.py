"""Gegenprobe mit gelockerter Struktur (tools/gex_strukturprobe.py): mehrere Maschinen und andere Prioritätsregeln.

Ergebnis, auf das README und App sich stützen: Bei gleichen Maschinen mit gemeinsamer Schlange nach Ankunft wird mit Ausfall
nie ein Auftrag früher fertig; bei kürzester Dauer zuerst, letzter Ankunft zuerst und kürzester Schlange schon, und dann gibt es
Kopplungen mit denselben Verteilungen je Welt, die unter „am Auftrag“ liegen."""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

import gex_algorithm as A

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import gex_strukturprobe as S  # noqa: E402

F = Fraction


@pytest.fixture(scope="module")
def results():
    return {(name, D): S.enumerate_structure(name, 8, D) for name in S.STRUCTURES for D in range(5)}


def test_single_machine_fifo_matches_the_demo_core(results):
    for D in range(5):
        r = results[("fifo1", D)]
        assert [float(x) for x in r["p0"]] == pytest.approx(A.late_probs(A.STANDARD, 8, 0), abs=1e-12)
        assert [float(x) for x in r["p1"]] == pytest.approx(A.late_probs(A.STANDARD, 8, D), abs=1e-12)


def test_hand_example_shortest_duration_first_finishes_a_job_earlier_with_outage():
    """Dauern 1, 1, 3, 1; Ankunft 0, 2, 4, 6. Ohne Ausfall: 1, 3, 7, 8. Mit 2 Stillstand ab 4 wählt die Regel bei 6 den
    kurzen Auftrag 4 zuerst: Er ist bei 7 fertig (früher als 8), Auftrag 3 erst bei 10."""
    durations = (1, 1, 3, 1)
    for rule in ("spt", "lcfs"):
        assert S.finish_priority(durations, 0, rule, 2) == [1, 3, 7, 8]
        assert S.finish_priority(durations, 2, rule, 2) == [1, 3, 10, 7]


def test_hand_example_two_machines_with_a_common_queue():
    """Ankunft 0, 1, 2, 3, Dauern 3, 1, 1, 3. Ohne Ausfall: 3, 2, 3, 6. Mit 2 vor Auftrag 3 steht die zweite Maschine
    (frei bei 2) bis 4, Auftrag 3 endet bei 5, Auftrag 4 nimmt die erste Maschine (frei bei 3) und endet bei 6."""
    assert S.finish_fifo((3, 1, 1, 3), 0, 2, 1) == [3, 2, 3, 6]
    assert S.finish_fifo((3, 1, 1, 3), 2, 2, 1) == [3, 2, 5, 6]


@pytest.mark.parametrize("name", ["fifo1", "fifo2", "fifo3"])
def test_common_queue_in_arrival_order_keeps_monotonicity(results, name):
    for D in range(5):
        r = results[(name, D)]
        assert r["earlier_pairs"] == 0
        assert all(g == 0 for g in r["helped"])
        s = S.shares(r)
        if s is not None:
            assert s["job"] == s["low"] and s["new"] >= s["low"]


@pytest.mark.parametrize("name", ["jsq2", "spt", "lcfs"])
def test_other_rules_let_jobs_finish_earlier_and_move_same_job_above_the_per_job_bound(results, name):
    for D in range(1, 5):
        r = results[(name, D)]
        assert r["earlier_pairs"] > 0 and sum(r["helped"]) > 0
        s = S.shares(r)
        assert s["job"] > s["low"]
    assert S.shares(results[(name, 0)])["job"] == 0              # ohne Wirkung bleibt „am Auftrag“ bei 0


def test_with_last_arrival_first_the_outage_even_lowers_a_job_late_probability(results):
    assert any(S.shares(results[("lcfs", D)])["jobs_better"] > 0 for D in range(1, 5))
    assert all(S.shares(results[("fifo1", D)])["jobs_better"] == 0 for D in range(5))


def test_with_arrival_gap_two_several_machines_have_late_jobs_only_with_the_outage():
    """Grundlage der README-Klammer zur Wahl des Ankunftsabstands 1: Bei Abstand 2 ist nur ohne Ausfall niemand zu spät."""
    for name in ("fifo2", "fifo3", "jsq2"):
        for D in range(5):
            r = S.enumerate_structure(name, 8, D, gap=2)
            assert sum(r["p0"]) == 0, (name, D)
            assert (sum(r["p1"]) > 0) == (D > 0), (name, D)
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    assert "bei Abstand 2 wäre ohne Ausfall niemand zu spät" in readme


def pattern_lp(r):
    """Kleinster Anteil über ALLE Kopplungen der Verspätungsmuster (jede lässt sich zu einer Kopplung der ganzen
    Protokolle mit denselben Verteilungen je Welt ergänzen)."""
    linprog = pytest.importorskip("scipy.optimize").linprog
    sparse = pytest.importorskip("scipy.sparse")
    keys0, keys1 = list(r["law0"]), list(r["law1"])
    cost = [sum(b and not a for a, b in zip(x, y)) for x in keys0 for y in keys1]
    m = sparse.lil_matrix((len(keys0) + len(keys1), len(cost)))
    for i in range(len(keys0)):
        m[i, i * len(keys1):(i + 1) * len(keys1)] = 1
    for j in range(len(keys1)):
        m[len(keys0) + j, j::len(keys1)] = 1
    rhs = [float(r["law0"][k]) for k in keys0] + [float(r["law1"][k]) for k in keys1]
    res = linprog(cost, A_eq=sparse.csr_matrix(m), b_eq=rhs, bounds=(0, None), method="highs")
    assert res.status == 0
    return res.fun / float(sum(r["p1"]))


def test_shortest_duration_first_has_a_coupling_below_same_job(results):
    """Zahl der App und README: 8 Aufträge, D = 2: am Auftrag 79,0 %, eine andere Kopplung 70,1 %."""
    r = results[("spt", 2)]
    low = pattern_lp(r)
    assert f"{100 * float(S.shares(r)['job']):.1f}" == "79.0"
    assert f"{100 * low:.1f}" == "70.1"
    assert low < float(S.shares(r)["job"]) - 0.08


@pytest.mark.parametrize("name, D, job, minimum", [("jsq2", 2, "84.8", "81.1"), ("lcfs", 2, "72.9", "64.3")])
def test_other_loosened_structures_also_have_a_coupling_below_same_job(results, name, D, job, minimum):
    r = results[(name, D)]
    assert f"{100 * float(S.shares(r)['job']):.1f}" == job
    assert f"{100 * pattern_lp(r):.1f}" == minimum


def test_page_model_has_no_coupling_below_same_job(results):
    for D in (1, 2, 3, 4):
        r = results[("fifo1", D)]
        assert pattern_lp(r) == pytest.approx(float(S.shares(r)["job"]), abs=1e-7)


def test_structure_numbers_quoted_in_the_readme(results):
    rows = {"fifo2": ("83.9", "83.9", "95.4"), "jsq2": ("84.8", "81.1", "94.6"), "spt": ("79.0", "70.1", "88.2"),
            "lcfs": ("72.9", "62.1", "90.1")}
    for name, (job, low, new) in rows.items():
        s = S.shares(results[(name, 2)])
        assert tuple(f"{100 * float(s[k]):.1f}" for k in ("job", "low", "new")) == (job, low, new), name
    pairs = 8 * 3 ** 8
    assert pairs == 52488
    assert [results[(n, 2)]["earlier_pairs"] for n in ("fifo2", "jsq2", "spt", "lcfs")] == [0, 1848, 7797, 5970]
