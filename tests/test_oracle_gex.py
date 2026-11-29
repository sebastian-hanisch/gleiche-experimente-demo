"""Orakel: jede Kernroutine gegen einen anderen Rechenweg (vollständige Aufzählung in Brüchen, lineare Programme, Max-Fluss).

Handwerte stehen als Rechnung da. Zufällige Parameter (Dauern, Wahrscheinlichkeiten, Ankunftsabstand, Frist, Ausfall-Auftrag)
haben feste Zufalls-Seeds."""

import itertools
import random
from fractions import Fraction

import numpy as np
import pytest

import gex_algorithm as A
import gex_couplings as K
import gex_day as G
import gex_oracle_helpers as H

F = Fraction
EXACT = H.standard_exact()


# --- Handwerte ------------------------------------------------------------------------------------------------------------------

def test_two_job_example_by_hand():
    two = A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=2, deadline=3, outage_job=2)
    p0, p1 = A.late_probs(two, 2, 0), A.late_probs(two, 2, 1)
    assert p0 == [0, F(1, 4)] and p1 == [0, F(1, 2)]
    clock, shifted = K.clock(two, 2, 1), K.shifted_stream(two, 2, 1)
    assert A.share(A.harmed_job(p0, p1), p1) == F(1, 2)
    assert A.share(A.harmed_new(p0, p1), p1) == F(3, 4)
    assert A.share(clock.harmed, p1) == F(3, 4)
    assert A.share(shifted.harmed, p1) == F(3, 4)
    zero = A.late_probs(two, 2, 0)
    assert A.share(A.harmed_job(p0, zero), zero) == 0
    assert A.share(A.harmed_new(p0, zero), zero) == F(3, 4)
    assert A.share(K.clock(two, 2, 0).harmed, zero) == 0
    assert A.share(K.shifted_stream(two, 2, 0).harmed, zero) == F(1, 2)           # P(u1 = 3, u3 = 3, u2 = 1) / (1/4)
    assert A.share_bounds(p0, p1) == (F(1, 2), 1)
    assert A.share_bounds(p0, zero) == (0, 1)


@pytest.mark.parametrize("observed, expected", [((3, 3), (0, F(1, 2), F(3, 4))), ((1, 3), (1, 1, F(3, 4)))])
def test_two_job_single_days_by_hand(observed, expected):
    two = A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=2, deadline=3, outage_job=2)
    row = G.day_rows(two, observed, 1)[-1]
    assert (row.on_time_job, row.on_time_clock, row.on_time_new) == expected


def test_example_day_with_eight_jobs_by_hand():
    """Auftrag 3 beginnt ohne Ausfall bei 4 (nie beobachtet): dauert er 1 oder 2 (4/5), ist Auftrag 8 pünktlich;
    dauert er 3, noch mit 31/50."""
    row = G.day_rows(A.STANDARD, (2, 2, 2, 2, 2, 2, 3, 3), 2)[-1]
    assert (row.job, row.on_time_job, row.flow_observed, row.flow_job) == (8, 0, 6, 4)
    assert row.on_time_clock == F(4, 5) + F(1, 5) * F(31, 50) == F(231, 250)
    assert row.on_time_new == pytest.approx(0.789944, abs=1e-6)


def test_bridge_day_by_hand_fractions():
    p0, p1 = A.late_probs(EXACT, 6, 0)[-1], A.late_probs(EXACT, 6, 2)[-1]
    assert (p0, p1) == (F(8481, 50000), F(151741, 250000))
    days0 = H.brute_marginals(EXACT, 6, 0)
    days1 = H.brute_marginals(EXACT, 6, 2)
    assert (days0[-1], days1[-1]) == (p0, p1)


# --- Zufällige Parameter gegen vollständige Aufzählung --------------------------------------------------------------------------

def instances(count, seed, n_max):
    rng = random.Random(seed)
    for _ in range(count):
        yield H.random_model(rng), rng.randint(1, n_max), rng.randint(0, 4)


def test_late_probabilities_and_same_job_coupling_against_enumeration():
    for model, n, D in instances(60, 11, 5):
        p0, p1 = A.late_probs(model, n, 0), A.late_probs(model, n, D)
        assert p0 == H.brute_marginals(model, n, 0)
        assert p1 == H.brute_marginals(model, n, D)
        harmed, helped = H.brute_same_job(model, n, D)
        assert helped == [0] * n                       # Monotonie: mit Ausfall wird mit denselben Dauern keiner früher fertig
        assert harmed == A.harmed_job(p0, p1)


def test_new_seed_formula_against_enumeration_of_day_pairs():
    for model, n, D in instances(30, 12, 4):
        p0, p1 = A.late_probs(model, n, 0), A.late_probs(model, n, D)
        harmed, helped = H.brute_new_seed(model, n, D)
        assert harmed == A.harmed_new(p0, p1)
        assert [a - b for a, b in zip(harmed, helped)] == A.netto(p0, p1)


def test_shifted_stream_against_enumeration_of_streams():
    rng = random.Random(13)
    for model, n, D in instances(40, 14, 5):
        shift_from = rng.randint(1, 3)
        got = K.shifted_stream(model, n, D, shift_from)
        harmed, helped = H.brute_shifted(model, n, D, shift_from)
        assert list(got.harmed) == harmed and list(got.helped) == helped


def test_shifted_stream_default_position_is_before_the_outage_job():
    got = K.shifted_stream(EXACT, 6, 2)
    harmed, helped = H.brute_shifted(EXACT, 6, 2, shift_from=3)
    assert list(got.harmed) == harmed and list(got.helped) == helped


def test_clock_recursion_against_lazy_time_enumeration():
    for model, n, D in instances(60, 15, 4):
        got = K.clock(model, n, D)
        harmed, helped = H.lazy_clock(model, n, D)
        assert list(got.harmed) == harmed and list(got.helped) == helped, (model, n, D)


def test_clock_recursion_against_lazy_enumeration_for_the_page_model():
    for n, D in ((6, 0), (6, 2), (6, 4), (7, 1)):
        got = K.clock(EXACT, n, D)
        harmed, helped = H.lazy_clock(EXACT, n, D)
        assert list(got.harmed) == harmed and list(got.helped) == helped


def mini_models():
    yield A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=2, deadline=3, outage_job=2), 3, 1
    yield A.Model(durations=(1, 2), probs=(F(1, 3), F(2, 3)), gap=1, deadline=2, outage_job=2), 4, 2
    yield A.Model(durations=(1, 3), probs=(F(2, 5), F(3, 5)), gap=2, deadline=3, outage_job=3), 4, 1


@pytest.mark.parametrize("model, n, D", list(mini_models()))
def test_clock_and_single_day_against_all_vectors_over_time_points(model, n, D):
    """Vollständig statt Stichprobe: jeder Vektor über alle Zeitpunkte, daraus beide Welten."""
    harmed = [F(0)] * n
    seen = {}                                          # beobachtete Dauern (Welt 1) -> [Gewicht, Gewicht pünktlich je Auftrag]
    for w, slots in H.full_slot_vectors(model, n, D):
        durs0, done0 = H.slot_world(model, slots, n, 0)
        durs1, done1 = H.slot_world(model, slots, n, D)
        late0 = [f - i * model.gap > model.deadline for i, f in enumerate(done0)]
        late1 = [f - i * model.gap > model.deadline for i, f in enumerate(done1)]
        for i in range(n):
            harmed[i] += w * (late1[i] and not late0[i])
        entry = seen.setdefault(tuple(durs1), [F(0), [F(0)] * n])
        entry[0] += w
        for i in range(n):
            entry[1][i] += w * (not late0[i])
    assert list(K.clock(model, n, D).harmed) == harmed
    for durs, (total, on_time) in seen.items():
        assert G.clock_answers(model, durs, D) == [x / total for x in on_time], durs


@pytest.mark.parametrize("n, D", [(6, 0), (6, 2), (8, 1), (8, 2), (8, 3), (8, 4)])
def test_weighted_mean_of_single_day_answers_equals_the_joint_calculation(n, D):
    total = [0.0] * n
    weight = [0.0] * n
    p1 = A.late_probs(A.STANDARD, n, D)
    for w, durs in H.weighted_days(EXACT, n):
        for row in G.day_rows(A.STANDARD, durs, D):
            total[row.job - 1] += float(w) * float(row.on_time_clock)
            weight[row.job - 1] += float(w)
    clock = K.clock(A.STANDARD, n, D)
    assert total == pytest.approx(list(clock.harmed), abs=1e-12)
    assert weight == pytest.approx(p1, abs=1e-12)


def test_day_statistics_agree_with_the_joint_calculation():
    for D in range(5):
        stats = G.all_days(A.STANDARD, 8, D)
        p0, p1 = A.late_probs(A.STANDARD, 8, 0), A.late_probs(A.STANDARD, 8, D)
        assert stats.days == 3 ** 8
        assert stats.late_pairs == pytest.approx(sum(p1), abs=1e-9)
        assert stats.share_job == pytest.approx(A.share(A.harmed_job(p0, p1), p1), abs=1e-9)
        assert stats.share_clock == pytest.approx(A.share(K.clock(A.STANDARD, 8, D).harmed, p1), abs=1e-9)


# --- Schranken: lineare Programme und Max-Fluss --------------------------------------------------------------------------------

def test_per_job_bounds_against_a_transport_lp():
    linprog = pytest.importorskip("scipy.optimize").linprog
    for D in (0, 1, 2, 3, 4):
        p0, p1 = A.late_probs(A.STANDARD, 8, 0), A.late_probs(A.STANDARD, 8, D)
        lo, hi = A.bounds_per_job(p0, p1)
        for j in range(8):
            # Variablen: P(Y0 = a, Y1 = b) für a, b in {0, 1}; Reihenfolge 00, 01, 10, 11; harmed ist die zweite
            eq = [[0, 0, 1, 1], [0, 1, 0, 1], [1, 1, 1, 1]]
            rhs = [p0[j], p1[j], 1.0]
            for sign, expected in ((1, lo[j]), (-1, hi[j])):
                res = linprog([0, sign, 0, 0], A_eq=eq, b_eq=rhs, bounds=(0, None), method="highs")
                assert res.status == 0
                assert sign * res.fun == pytest.approx(expected, abs=1e-7)


def late_patterns(n, D):
    """Verteilung des Verspätungsmusters einer Welt als Bitmaske, in ganzen Zehnteln (exakt, Nenner 10**n)."""
    law = {(None, 0): 1}
    for i in range(n):
        new = {}
        for (flow, mask), w in law.items():
            wait = 0 if flow is None else max(flow - 2, 0)
            for d, q in ((1, 3), (2, 5), (3, 2)):
                f = wait + (D if i == 2 else 0) + d
                key = (f, mask | (int(f > 3) << i))
                new[key] = new.get(key, 0) + w * q
        law = new
    out = {}
    for (_, mask), w in law.items():
        out[mask] = out.get(mask, 0) + w
    return out


@pytest.mark.parametrize("D", [0, 1, 2, 3, 4])
def test_lower_bound_is_reached_by_a_coupling_over_all_late_patterns(D):
    """LP über alle Kopplungen der Verspätungsmuster (n = 6): das Minimum ist genau „am Auftrag“."""
    linprog = pytest.importorskip("scipy.optimize").linprog
    law0, law1 = late_patterns(6, 0), late_patterns(6, D)
    keys0, keys1 = list(law0), list(law1)
    cost = [bin(y & ~x).count("1") for x in keys0 for y in keys1]
    eq = [[int(i == r) for i in range(len(keys0)) for _ in keys1] for r in range(len(keys0))]
    eq += [[int(j == c) for _ in keys0 for j in range(len(keys1))] for c in range(len(keys1))]
    rhs = [law0[k] / 10 ** 6 for k in keys0] + [law1[k] / 10 ** 6 for k in keys1]
    p0, p1 = A.late_probs(A.STANDARD, 6, 0), A.late_probs(A.STANDARD, 6, D)
    res = linprog(cost, A_eq=eq, b_eq=rhs, bounds=(0, None), method="highs")
    assert res.status == 0
    assert res.fun / sum(p1) == pytest.approx(A.share(A.harmed_job(p0, p1), p1), abs=1e-7)


def missing_mass_for_joint_upper_bound(n, D):
    """Max-Fluss: Gibt es eine Kopplung, in der JEDER Auftrag seine obere Schranke erreicht?
    Aufträge mit p0 + p1 <= 1 dürfen nie in beiden Welten zu spät sein, die übrigen nie in beiden pünktlich (Bit spiegeln,
    dann wieder „nie beide gesetzt“). Netz: Muster x -> Komplement(x) -> Teilmengen davon -> Muster y."""
    sparse = pytest.importorskip("scipy.sparse")
    csgraph = pytest.importorskip("scipy.sparse.csgraph")
    p0, p1 = A.late_probs(A.STANDARD, n, 0), A.late_probs(A.STANDARD, n, D)
    mirror = sum(1 << k for k in range(n) if p0[k] + p1[k] > 1 + 1e-12)
    law0, law1 = late_patterns(n, 0), late_patterns(n, D)
    size, total = 1 << n, 10 ** n
    exact = total < 2 ** 31
    scale = total if exact else 2 * 10 ** 9

    def integers(law):
        vec = [0] * size
        for mask, w in law.items():
            vec[mask ^ mirror] += w
        if exact:
            return np.array(vec, dtype=np.int64)
        raw = [v * scale for v in vec]
        base = [r // total for r in raw]
        order = sorted(range(size), key=lambda i: raw[i] % total, reverse=True)
        for i in order[: scale - sum(base)]:
            base[i] += 1
        return np.array(base, dtype=np.int64)

    index = np.arange(size)
    source, sink = 2 * size, 2 * size + 1
    rows = [np.full(size, source), index, size + index]
    cols = [index, size + (index ^ (size - 1)), np.full(size, sink)]
    caps = [integers(law0), np.full(size, scale), integers(law1)]
    for bit in range(n):
        has = index[(index >> bit) & 1 == 1]
        rows.append(size + has)
        cols.append(size + (has ^ (1 << bit)))
        caps.append(np.full(len(has), scale))
    graph = sparse.csr_matrix((np.concatenate(caps).astype(np.int32), (np.concatenate(rows), np.concatenate(cols))),
                              shape=(2 * size + 2,) * 2)
    return (scale - csgraph.maximum_flow(graph, source, sink).flow_value) / scale, exact


@pytest.mark.parametrize("n", [6, 8, 10, 12, 14])
def test_upper_bound_is_jointly_reached_up_to_fourteen_jobs(n):
    """Grundlage des Satzes „Auch die obere Grenze erreicht eine Kopplung für alle Aufträge zugleich“.
    n = 6 und 8 ganzzahlig exakt; 10 bis 14 mit auf 2e9 gerundeten Kapazitäten."""
    for D in range(5):
        missing, exact = missing_mass_for_joint_upper_bound(n, D)
        assert exact == (n <= 8)
        assert missing == 0, (n, D, missing)


def test_upper_bound_per_job_is_not_automatically_joint_counterexample():
    """Abstrakt (nicht das Modell): verspätet ist in beiden Welten gleichverteilt {1,2}, {1,3}, {2,3} oder niemand.
    Je Auftrag p0 = p1 = 1/2, gemeinsam sind höchstens 2/3 möglich."""
    linprog = pytest.importorskip("scipy.optimize").linprog
    sets = (0b011, 0b101, 0b110, 0b000)
    cost = [-bin(y & ~x).count("1") for x in sets for y in sets]
    eq = [[int(r == i) for r in range(4) for _ in range(4)] for i in range(4)]
    eq += [[int(c == i) for _ in range(4) for c in range(4)] for i in range(4)]
    res = linprog(cost, A_eq=eq, b_eq=[0.25] * 8, bounds=(0, None), method="highs")
    for bit in range(3):
        p = sum((m >> bit) & 1 for m in sets) / 4
        assert p == 0.5 and min(p, 1 - p) == p                    # Schranke je Auftrag: 100 %
    assert -res.fun / 1.5 == pytest.approx(float((F(1, 4) * 2 + F(1, 2)) / F(3, 2)), abs=1e-9)


def test_transition_counts_are_positive_and_grow_with_the_shift():
    small, large = K.clock(A.STANDARD, 8, 2), K.clock(A.STANDARD, 40, 2)
    assert 0 < small.transitions < large.transitions
    assert A.count_marginal_transitions(A.STANDARD, 8, 2) == 150
    assert A.count_marginal_transitions(A.STANDARD, 40, 2) == 2790
