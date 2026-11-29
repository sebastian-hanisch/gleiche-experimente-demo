"""Eigenschaften und Gegenproben zu den Absolutaussagen der Seite."""

import itertools
import random
from fractions import Fraction

import pytest

import gex_algorithm as A
import gex_constants as C
import gex_couplings as K
import gex_day as G
import gex_oracle_helpers as H

F = Fraction
EXACT = H.standard_exact()
QUANTILE = (1, 1, 1, 2, 2, 2, 2, 2, 3, 3)          # Dauer zu einer gleichverteilten Zehnerzahl 0..9


# --- Jede Kopplung lässt das Gesetz jeder Welt unverändert ----------------------------------------------------------------------

def protocol_laws(n, D):
    """Je Kopplung das Gesetz des ganzen Fertigstellungsvektors beider Welten (eigene Konstruktion jeder Kopplung)."""
    laws = {}

    def add(name, w, done0, done1):
        a, b = laws.setdefault(name, ({}, {}))
        a[tuple(done0)] = a.get(tuple(done0), 0) + w
        b[tuple(done1)] = b.get(tuple(done1), 0) + w

    for w, durs in H.weighted_days(EXACT, n):
        add("am Auftrag", w, H.finishes(EXACT, durs, 0), H.finishes(EXACT, durs, D))
    days = [(w, H.finishes(EXACT, d, 0), H.finishes(EXACT, d, D)) for w, d in H.weighted_days(EXACT, n)]
    for w, done0, _ in days:
        for v, _, done1 in days:
            add("neuer Seed", w * v, done0, done1)
    for w, stream in H.weighted_days(EXACT, n + 1):
        add("verschobener Strom", w, H.finishes(EXACT, stream[:n], 0), H.finishes(EXACT, H.shifted_durations(EXACT, stream, 3), D))
    for w, done0, done1 in H.lazy_clock_paths(EXACT, n, D):
        add("an der Uhrzeit", w, done0, done1)
    for tenths in itertools.product(range(10), repeat=n):
        durs0 = [QUANTILE[k] for k in tenths]
        durs1 = [QUANTILE[9 - k] for k in tenths]
        add("antithetisch", F(1, 10 ** n), H.finishes(EXACT, durs0, 0), H.finishes(EXACT, durs1, D))
    return laws


def reference_law(n, D):
    law = {}
    for w, durs in H.weighted_days(EXACT, n):
        key = tuple(H.finishes(EXACT, durs, D))
        law[key] = law.get(key, 0) + w
    return law


def test_all_five_couplings_give_each_world_the_same_law_of_the_whole_protocol():
    n, D = 5, 2
    laws = protocol_laws(n, D)
    assert set(laws) == {"am Auftrag", "neuer Seed", "verschobener Strom", "an der Uhrzeit", "antithetisch"}
    ref0, ref1 = reference_law(n, 0), reference_law(n, D)
    assert len(ref0) > 20
    for name, (law0, law1) in laws.items():
        assert law0 == ref0, name
        assert law1 == ref1, name


def test_counter_sample_assigning_numbers_by_value_changes_the_law_and_the_netto():
    """Teilt die Welt mit Ausfall dieselben Zahlen sortiert zu (nach ihrem Wert), ist ihr Gesetz nicht mehr das der Welt."""
    n, D = 5, 2
    law = {}
    harmed, helped = [F(0)] * n, [F(0)] * n
    for w, durs in H.weighted_days(EXACT, n):
        done1 = H.finishes(EXACT, sorted(durs), D)
        law[tuple(done1)] = law.get(tuple(done1), 0) + w
        H._add(harmed, helped, w, H.lates(EXACT, durs, 0), [f - 2 * i > 3 for i, f in enumerate(done1)])
    assert law != reference_law(n, D)
    p0, p1 = A.late_probs(EXACT, n, 0), A.late_probs(EXACT, n, D)
    assert [a - b for a, b in zip(harmed, helped)] != A.netto(p0, p1)


# --- Netto, Schranken, Grenzfälle ----------------------------------------------------------------------------------------------

def random_cases(count, seed, n_max=8):
    rng = random.Random(seed)
    for _ in range(count):
        yield H.random_model(rng), rng.randint(1, n_max), rng.randint(0, 4)


def test_netto_is_the_same_for_every_coupling():
    for model, n, D in random_cases(40, 21, 7):
        p0, p1 = A.late_probs(model, n, 0), A.late_probs(model, n, D)
        for joint in (K.clock(model, n, D), K.shifted_stream(model, n, D)):
            assert [h - g for h, g in zip(joint.harmed, joint.helped)] == A.netto(p0, p1)


def test_every_coupling_stays_inside_the_per_job_bounds():
    for model, n, D in random_cases(40, 22, 7):
        p0, p1 = A.late_probs(model, n, 0), A.late_probs(model, n, D)
        lo, hi = A.bounds_per_job(p0, p1)
        for harmed in (A.harmed_job(p0, p1), A.harmed_new(p0, p1), K.clock(model, n, D).harmed, K.shifted_stream(model, n, D).harmed):
            assert all(a <= h <= b for a, h, b in zip(lo, harmed, hi))


def test_same_job_is_the_lower_bound_for_loosened_parameters():
    """300 Zufallsfälle (Dauern, Wahrscheinlichkeiten, Abstand, Frist, Ausfall-Auftrag, D): kein Auftrag wird früher fertig."""
    rng = random.Random(23)
    pairs = 0
    for _ in range(300):
        model = H.random_model(rng, max_values=3)
        n, D = rng.randint(1, 5), rng.randint(0, 6)
        for _, durs in H.weighted_days(model, n):
            a, b = H.finishes(model, durs, 0), H.finishes(model, durs, D)
            assert all(y >= x for x, y in zip(a, b))
            pairs += n
    assert pairs > 30_000


def test_no_job_finishes_earlier_with_outage_in_the_page_model_all_days_of_eight_jobs():
    for D in range(7):
        for _, durs in H.weighted_days(EXACT, 8):
            assert all(y >= x for x, y in zip(H.finishes(EXACT, durs, 0), H.finishes(EXACT, durs, D)))


def test_outage_without_effect_gives_zero_for_same_job_and_clock_but_not_for_a_new_seed():
    for model, n, _ in random_cases(25, 24, 6):
        p0 = A.late_probs(model, n, 0)
        if sum(p0) == 0:
            continue
        assert all(h == 0 for h in A.harmed_job(p0, p0))
        assert all(h == 0 for h in K.clock(model, n, 0).harmed)
        assert A.share(A.harmed_new(p0, p0), p0) == sum(p * (1 - p) for p in p0) / sum(p0)


def test_renaming_the_time_unit_changes_no_answer():
    for model, n, D in random_cases(20, 25, 6):
        factor = 3
        scaled = A.Model(durations=tuple(factor * d for d in model.durations), probs=model.probs, gap=factor * model.gap,
                         deadline=factor * model.deadline, outage_job=model.outage_job)
        for d_val, d_scaled in ((0, 0), (D, factor * D)):
            assert A.late_probs(model, n, d_val) == A.late_probs(scaled, n, d_scaled)
            assert K.clock(model, n, d_val).harmed == K.clock(scaled, n, d_scaled).harmed
            assert K.shifted_stream(model, n, d_val).harmed == K.shifted_stream(scaled, n, d_scaled).harmed


@pytest.mark.parametrize("D", range(5))
def test_the_first_n_jobs_of_the_longest_shift_are_the_shorter_shift(D):
    """Grundlage dafür, dass die App nur die Schicht mit 40 Aufträgen rechnet und daraus alle Längen ableitet."""
    long_p1 = A.late_probs(A.STANDARD, 40, D)
    long_clock = K.clock(A.STANDARD, 40, D)
    long_shift = K.shifted_stream(A.STANDARD, 40, D)
    for n in (6, 8, 14, 23):
        assert A.late_probs(A.STANDARD, n, D) == pytest.approx(long_p1[:n], abs=1e-15)
        assert list(K.clock(A.STANDARD, n, D).harmed) == pytest.approx(list(long_clock.harmed[:n]), abs=1e-13)
        assert list(K.shifted_stream(A.STANDARD, n, D).harmed) == pytest.approx(list(long_shift.harmed[:n]), abs=1e-13)


def test_float_core_agrees_with_exact_fractions():
    for n, D in ((8, 2), (14, 3), (20, 1)):
        exact = K.clock(EXACT, n, D).harmed
        assert list(K.clock(A.STANDARD, n, D).harmed) == pytest.approx([float(x) for x in exact], abs=1e-12)
        assert A.late_probs(A.STANDARD, n, D) == pytest.approx([float(x) for x in A.late_probs(EXACT, n, D)], abs=1e-12)


# --- Einzeltag -----------------------------------------------------------------------------------------------------------------

def test_at_a_single_day_the_clock_can_answer_below_the_same_job_answer():
    """„An der Uhrzeit nie unter am Auftrag“ gilt nur im Mittel: an diesem Tag ist die Uhrzeit-Antwort 0, am Auftrag 1."""
    row = G.day_rows(A.STANDARD, (2, 3, 3, 1, 1, 3, 3, 1), 2)[-1]
    assert (row.job, row.on_time_job, row.on_time_clock, row.category) == (8, 1, 0, "gegenteil")


def test_new_seed_answers_the_same_for_a_job_number_on_every_day():
    answers = {}
    for durs in itertools.product((1, 2, 3), repeat=6):
        for row in G.day_rows(A.STANDARD, durs, 2):
            answers.setdefault(row.job, set()).add(row.on_time_new)
    assert set(answers) == {2, 3, 4, 5, 6}                       # Auftrag 1 ist nie zu spät
    assert all(len(values) == 1 for values in answers.values())
    assert len({next(iter(v)) for v in answers.values()}) > 1    # aber nicht über Auftragsnummern hinweg


def test_outage_without_effect_answers_no_for_every_late_job_on_every_day():
    for durs in itertools.product((1, 2, 3), repeat=8):
        for row in G.day_rows(A.STANDARD, durs, 0):
            assert row.on_time_job == 0 and row.on_time_clock == 0


# --- Nullprobe: notwendig, nicht hinreichend -------------------------------------------------------------------------------------

def stream_build(D, draws_when_zero):
    """Zwei Aufträge, Dauer 1 oder 3: der Ausfallbaustein zieht vor Auftrag 2 immer oder nur bei D > 0."""
    two = A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=2, deadline=3, outage_job=2)
    harmed = late = F(0)
    same_index = True
    for w, stream in H.weighted_days(two, 3):
        shifted = draws_when_zero or D > 0
        index1 = [0, 2 if shifted else 1]
        l0 = H.lates(two, stream[:2], 0)[1]
        l1 = H.lates(two, [stream[i] for i in index1], D)[1]
        late += w * l1
        harmed += w * (l1 and not l0)
        same_index = same_index and index1 == [0, 1]
    return harmed / late, same_index


def test_a_component_drawing_only_for_positive_d_passes_the_null_test_and_still_slips():
    assert stream_build(0, draws_when_zero=False) == (0, True)
    share, same = stream_build(1, draws_when_zero=False)
    assert share == F(3, 4) and not same                          # gebunden wäre 1/2
    assert stream_build(0, draws_when_zero=True)[0] == F(1, 2)    # der immer ziehende Baustein fällt durch


def test_draw_table_shows_the_slip_from_the_outage_job_on():
    bound = G.draw_table(A.STANDARD, 7, 10, 2, shifted=False)
    shifted = G.draw_table(A.STANDARD, 7, 10, 2, shifted=True)
    assert all(r.draw0 == r.draw1 == r.job for r in bound)
    assert all(r.value0 == r.value1 for r in bound)
    assert [r.draw1 - r.draw0 for r in shifted] == [0, 0] + [1] * 8
    stream = G.draw_stream(A.STANDARD, 7, 11)
    for r in shifted:
        assert r.value0 == stream[r.draw0 - 1] and r.value1 == stream[r.draw1 - 1]
    assert [r.late0 for r in shifted] == [s.late for s in A.schedule(A.STANDARD, [r.value0 for r in shifted], 0)]
    assert [r.late1 for r in shifted] == [s.late for s in A.schedule(A.STANDARD, [r.value1 for r in shifted], 2)]


def test_a_longer_shift_only_extends_the_shown_day():
    short, long = G.observed_day(A.STANDARD, 1234, 8), G.observed_day(A.STANDARD, 1234, 40)
    assert long[:8] == short


def test_clock_example_uses_observed_values_wherever_a_time_point_was_used():
    for seed in range(40):
        durs = G.observed_day(A.STANDARD, seed, 12)
        used = {s.start: s.duration for s in A.schedule(A.STANDARD, durs, 3)}
        steps = G.clock_example(A.STANDARD, durs, 3, seed)
        for c in steps:
            assert c.observed == (c.step.start in used)
            if c.observed:
                assert c.step.duration == used[c.step.start]
        # die gezeigte Welt ohne Ausfall ist eine gültige Welt ohne Ausfall zu ihren eigenen Dauern
        assert [c.step for c in steps] == A.schedule(A.STANDARD, [c.step.duration for c in steps], 0)


def test_drawn_durations_follow_the_distribution():
    """Grobe Kontrolle des gezeigten Tages: 60 000 Ziehungen, Anteile 0,3 / 0,5 / 0,2 auf drei Standardfehler genau."""
    values = [d for seed in range(1500) for d in G.observed_day(A.STANDARD, seed, 40)]
    for value, p in zip((1, 2, 3), (0.3, 0.5, 0.2)):
        share = values.count(value) / len(values)
        assert abs(share - p) < 3 * (p * (1 - p) / len(values)) ** 0.5


def test_day_count_constant():
    assert C.DAY_STATS_N == 8 and 3 ** C.DAY_STATS_N == 6561
