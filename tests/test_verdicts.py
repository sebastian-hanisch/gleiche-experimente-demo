"""Verdikte als reine Funktionen: zuerst an handgesetzten Werten (Schwellen, jede Zahl im Text), dann über ALLE Reglerstellungen
(18 Längen mal 5 Ausfalldauern, 90 Stellungen) gegen die berechneten Größen, die Tagesverdikte zusätzlich über viele Zufalls-Seeds."""

import random
from fractions import Fraction

import pytest

import gex_algorithm as A
import gex_constants as C
import gex_couplings as K
import gex_day as G
import gex_evaluation as ev

F = Fraction
GRID = [(n, D) for n in C.N_VALUES for D in C.D_VALUES]


@pytest.fixture(scope="module")
def per_job():
    return {D: ev.per_job(D) for D in C.D_VALUES}


@pytest.fixture(scope="module")
def grid(per_job):
    return {(n, D): ev.shares(per_job[D], n) for n, D in GRID}


def shares(n=8, D=2, job=0.5, clock=0.52, new=0.9, shifted=0.5, lo=0.5, hi=1.0, p0=0.1, p1=0.4):
    return ev.Shares(n, D, job, clock, new, shifted, lo, hi, p0, p1, p1 - p0)


# --- handgesetzte Werte -----------------------------------------------------------------------------------------------------------

def test_same_verdict_names_both_late_shares_and_the_net_effect():
    kind, text = ev.verdict_same(shares(p0=0.12, p1=0.45))
    assert kind == "info"
    assert "12,0 %" in text and "45,0 %" in text and "netto 33,0 Punkte" in text


def test_core_verdict_for_an_outage_without_effect():
    kind, text = ev.verdict_core(shares(n=12, D=0, job=0, clock=0, new=0.7957))
    assert kind == "warning" and "12 Aufträge, D = 0" in text and "79,6 %" in text
    assert "Zwei Gegenwelten melden 0" in text


def test_core_verdict_threshold_of_two_points_is_inclusive():
    close = ev.verdict_core(shares(job=0.80, clock=0.81, new=0.82))
    assert "liegen die drei innerhalb von 2,0 Punkten" in close[1]
    far = ev.verdict_core(shares(job=0.80, clock=0.81, new=0.8201))
    assert "verschiedene Antworten" in far[1] and "innerhalb" not in far[1]
    assert "80,0 / 81,0 / 82,0 %" in far[1]


def test_bounds_verdict_texts_split_at_fourteen_jobs():
    reached = "Auch die obere Grenze erreicht eine Kopplung für alle Aufträge zugleich."
    open_ = "ob eine Kopplung sie für alle zugleich erreicht, ist nicht gezeigt"
    assert reached in ev.verdict_bounds(shares(n=14, D=2))[1]
    assert open_ in ev.verdict_bounds(shares(n=16, D=2))[1]
    assert "0 bis 100 %" in ev.verdict_bounds(shares(n=14, D=0, job=0, clock=0, lo=0, hi=1))[1]
    text = ev.verdict_bounds(shares(n=16, D=0, job=0, clock=0, new=0.742, lo=0, hi=1))[1]
    assert "neuer Seed: 74,2 %" in text and "Je Auftrag sind bis 100 % zulässig" in text and "nicht gezeigt" in text


def test_long_shift_verdict_ranks_the_cases():
    start = shares(n=6, job=0.80, new=0.88)
    assert "Ausgangspunkt der Kurve" in ev.verdict_long(start, start)[1]
    kind, text = ev.verdict_long(start, shares(n=20, job=0.545, new=0.773))
    assert kind == "info" and "sinkt" in text
    assert "von 80,0 % (6 Aufträge) auf 54,5 % (20 Aufträge)" in text and "von 88,0 auf 77,3 %" in text
    kind, text = ev.verdict_long(start, shares(n=20, D=0, job=0, clock=0, new=0.74))
    assert "bleiben bei jeder Länge 0" in text and "74,0 % (20 Aufträge)" in text
    kind, text = ev.verdict_long(start, shares(n=20, job=0.9, new=0.5))             # im Modell nicht erreichbar
    assert kind == "warning" and "sinkt" not in text


def stats(D=2, share_job=0.757, share_clock=0.764, opposite=0.132):
    return G.AllDays(8, D, 6561, 4.0, share_job, share_clock, 0.8, 0.4, opposite, 0.9, 0.35, ((0,) * 13, (0,) * 13))


def test_clock_verdict_names_both_means_the_gap_and_the_opposite_share():
    kind, text = ev.verdict_clock(stats())
    assert "75,70 gegen 76,40 %" in text and "Abstand 0,70 Punkte" in text and "13,2 % der Paare" in text
    assert "Kein Unterschied, an keinem Tag" in ev.verdict_clock(stats(D=0, share_job=0, share_clock=0, opposite=0))[1]


def test_stream_verdict_all_five_cases():
    a = ev.verdict_stream(False, 0, 8, 0.0, 0.0)
    assert a[0] == "success" and "Nullprobe besteht" in a[1] and "nur bei D > 0 zieht" in a[1]
    b = ev.verdict_stream(True, 0, 8, 0.3752, 0.0)
    assert b[0] == "error" and "37,5 %" in b[1] and "verrutscht" in b[1]
    c = ev.verdict_stream(False, 2, 8, 0.7572, 0.7572)
    assert c[0] == "success" and "Anteil 75,7 %" in c[1] and "dieselbe Ziehung" in c[1]
    d = ev.verdict_stream(True, 2, 6, 0.803216 + 1e-12, 0.803216)
    assert "Derselbe Anteil wie mit Bindung (80,32 %)" in d[1] and "belegt keine richtige" in d[1]
    e = ev.verdict_stream(True, 2, 40, 0.4060, 0.3599)
    assert "Anteil 40,60 %, mit Bindung 35,99 % (Abstand 4,61 Punkte), Netto unverändert" in e[1]
    tiny = ev.verdict_stream(True, 3, 8, 0.81821, 0.81817)
    assert "Abstand unter 0,01 Punkte" in tiny[1]


def test_stream_equality_tolerance_separates_rounding_noise_from_real_gaps():
    assert "Derselbe Anteil" in ev.verdict_stream(True, 2, 8, 0.5, 0.5 + 5e-10)[1]
    assert "Derselbe Anteil" not in ev.verdict_stream(True, 2, 8, 0.5, 0.5 + 5e-9)[1]


def day_row(job=8, a=0, q=F(231, 250), new=0.79):
    return G.DayRow(job, 6, 4, a, q, new, G.category(a, q))


def test_day_verdict_counts_categories_and_names_the_last_late_job():
    kind, text = ev.verdict_day(2, [day_row(5, 1, F(1), 0.9), day_row()])
    assert kind == "warning" and "Auftrag 8" in text and "am Auftrag **nein**" in text and "92,4 % ja" in text
    assert "Verspätete Aufträge an diesem Tag: 2; davon 1-mal „gleich“, 1-mal „das Gegenteil überwiegt“." in text
    kind, text = ev.verdict_day(2, [day_row(5, 1, F(1), 0.9)])
    assert kind == "info" and "Verspäteter Auftrag an diesem Tag: 1;" in text
    kind, text = ev.verdict_day(0, [day_row(q=F(0))])
    assert kind == "warning" and "nein" in text and "79,0 %" in text and "an jedem Tag" in text


def test_german_number_format():
    assert ev.de(1234.5678, 2) == "1234,57" and ev.de(-0.0001) == "0,0" and ev.de(-1.25, 1) == "-1,2"


# --- alle 90 Reglerstellungen ----------------------------------------------------------------------------------------------------

def test_core_verdict_is_true_in_all_90_positions(grid):
    close_positions = []
    for (n, D), s in grid.items():
        kind, text = ev.verdict_core(s)
        spread = 100 * (max(s.job, s.clock, s.new) - min(s.job, s.clock, s.new))
        assert f"{n} Aufträge, D = {D}:" in text
        if D == 0:
            assert s.job == 0 and abs(s.clock) < 1e-15 and s.new > 0.5
            assert "Zwei Gegenwelten melden 0" in text and ev.pct(s.new) in text
        elif "innerhalb von" in text:
            close_positions.append((n, D))
            assert spread <= 2.0
        else:
            assert spread > 2.0 and "verschiedene Antworten" in text
            for value in (s.job, s.clock, s.new):
                assert ev.pct_value(value) in text
    assert close_positions == [(6, 4), (8, 4)]


def test_bounds_verdict_is_true_in_all_90_positions(grid, per_job):
    below_100 = []
    for (n, D), s in grid.items():
        kind, text = ev.verdict_bounds(s)
        p0, p1 = per_job[D].p0[:n], per_job[D].p1[:n]
        lo, hi = A.bounds_per_job(p0, p1)
        for value in (s.job, s.clock, s.new, s.shifted):                      # jede Gegenwelt liegt im Bereich
            assert s.lo - 1e-12 <= value <= s.hi + 1e-12
        assert s.job == pytest.approx(s.lo, abs=1e-12)                       # „am Auftrag liegt auf der unteren Grenze“
        all_per_job_100 = all(abs(h - b) < 1e-15 for h, b in zip(hi, p1))
        assert all_per_job_100 == all(a + b <= 1 + 1e-12 for a, b in zip(p0, p1) if b > 0)
        if D <= 2:
            assert all_per_job_100 and s.hi == pytest.approx(1, abs=1e-12)
        else:
            below_100.append((n, D))
            assert s.hi < 0.9999
        if D == 0:
            assert s.lo == 0 and s.new > 0
            if n <= 14:
                assert "0 bis 100 %" in text and "jede Verspätung" in text
            else:
                assert "nicht gezeigt" in text and ev.pct(s.new) in text
        else:
            assert f"zwischen {ev.pct(s.lo)} und {ev.pct(s.hi)}" in text
            assert ev.pct(s.hi) == "100,0 %" if D <= 2 else ev.pct(s.hi) != "100,0 %"
            assert ("Auch die obere Grenze erreicht" in text) == (n <= 14)
            assert ("nicht gezeigt" in text) == (n >= 16)
    assert len(below_100) == 36


def test_long_shift_verdict_is_true_in_all_90_positions(grid, per_job):
    for D in C.D_VALUES:
        start = grid[(6, D)]
        for n in C.N_VALUES:
            s = grid[(n, D)]
            text = ev.verdict_long(start, s)[1]
            if D == 0:
                assert all(grid[(m, 0)].job == 0 and abs(grid[(m, 0)].clock) < 1e-15 for m in C.N_VALUES)
                assert ev.pct(s.new) in text
            elif n == 6:
                assert "Ausgangspunkt" in text
            else:
                assert 100 * (start.job - s.job) >= 2.2 and 100 * (start.new - s.new) >= 2.2
                assert "sinkt" in text and ev.pct(start.job) in text and ev.pct(s.job) in text and ev.pct(s.new) in text


def test_all_three_shares_fall_strictly_with_every_step_of_the_shift(grid):
    for D in (1, 2, 3, 4):
        for attr in ("job", "clock", "new"):
            values = [getattr(grid[(n, D)], attr) for n in C.N_VALUES]
            assert all(b < a for a, b in zip(values, values[1:])), (D, attr)


def test_same_verdict_net_effect_is_the_difference_in_all_90_positions(grid, per_job):
    for (n, D), s in grid.items():
        pj = per_job[D]
        for harmed, helped in ((pj.clock, pj.clock_helped), (pj.shifted, pj.shifted_helped)):
            assert sum(h - g for h, g in zip(harmed[:n], helped[:n])) / n == pytest.approx(s.netto, abs=1e-12)
        text = ev.verdict_same(s)[1]
        assert ev.pct(s.mean_p0) in text and ev.pct(s.mean_p1) in text and f"netto {ev.de(100 * s.netto)} Punkte" in text


def test_stream_verdict_is_true_in_all_90_positions_and_both_builds(grid):
    equal = []
    for (n, D), s in grid.items():
        bound_text = ev.verdict_stream(False, D, n, s.job, s.job)[1]
        kind, text = ev.verdict_stream(True, D, n, s.shifted, s.job)
        rows_bound = G.draw_table(ev.MODEL, 5, n, D, shifted=False)
        rows_shifted = G.draw_table(ev.MODEL, 5, n, D, shifted=True)
        assert all(r.draw0 == r.draw1 for r in rows_bound)
        assert all((r.draw0 == r.draw1) == (r.job < 3) for r in rows_shifted)
        if D == 0:
            assert s.job == 0 and "Nullprobe besteht" in bound_text
            assert s.shifted > 0.1 and kind == "error" and ev.pct(s.shifted) in text
        else:
            assert "Jeder Auftrag hat in beiden Welten dieselbe Ziehung" in bound_text and ev.pct(s.job) in bound_text
            if "Derselbe Anteil" in text:
                equal.append((n, D))
                assert abs(s.shifted - s.job) < 1e-12
            else:
                gap = 100 * (s.shifted - s.job)
                assert gap > 1e-6                               # verschoben liegt dann über der Bindung
                assert f"Abstand {ev.gap_text(gap)} Punkte" in text and "Netto unverändert" in text
    assert equal == [(6, 2), (6, 3), (6, 4), (8, 4)]


def test_clock_verdict_is_true_for_every_outage_length():
    for D in C.D_VALUES:
        st_ = ev.day_statistics(D)
        text = ev.verdict_clock(st_)[1]
        if D == 0:
            assert st_.share_job == 0 and st_.share_clock == 0 and st_.open_share == 0 and st_.opposite_share == 0
            assert "Kein Unterschied, an keinem Tag" in text
        else:
            assert ev.pct_value(st_.share_job, 2) in text and ev.pct(st_.share_clock, 2) in text
            assert ev.pct(st_.opposite_share) in text
            assert f"Abstand {ev.de(100 * abs(st_.share_clock - st_.share_job), 2)} Punkte" in text


def test_day_verdicts_are_true_for_many_random_days_in_all_90_positions():
    rng = random.Random(31)
    checked = 0
    for n, D in GRID:
        for seed in [rng.randrange(C.SEED_MAX + 1) for _ in range(6)] + [C.DEFAULT_SEED]:
            day = ev.day(ev.Settings(n, D, seed))
            kind, text = ev.verdict_day(D, day.rows)
            late_jobs = [s.job for s in day.observed if s.late]
            assert [r.job for r in day.rows] == late_jobs
            for r in day.rows:
                assert r.on_time_job == int(not day.same_job[r.job - 1].late)
                gap = abs(r.on_time_clock - r.on_time_job)
                assert r.category == ("gleich" if gap == 0 else "offen" if gap < F(1, 2) else "halb" if gap == F(1, 2) else "gegenteil")
                if D == 0:
                    assert r.on_time_job == 0 and r.on_time_clock == 0
            if not day.rows:
                assert "kein Auftrag zu spät" in text
            elif D == 0:
                assert f"Auftrag {late_jobs[-1]} trotzdem {ev.pct(day.rows[-1].on_time_new)}" in text
            else:
                last = day.rows[-1]
                assert f"Auftrag {last.job} (der letzte verspätete)" in text and f"({G.CATEGORY_TEXT[last.category]})" in text
                counts = ev.day_counts(day.rows)
                assert sum(counts.values()) == len(day.rows)
                for c, k in counts.items():
                    assert (f"{k}-mal „{G.CATEGORY_TEXT[c]}“" in text) == bool(k)
                assert (kind == "warning") == bool(counts["gegenteil"])
            checked += 1
    assert checked == 90 * 7


def test_bridge_appears_only_for_six_jobs_and_outage_two(per_job):
    assert [(n, D) for n, D in GRID if ev.shows_bridge(ev.Settings(n, D, 0))] == [(6, 2)]
    b = ev.bridge(per_job[2])
    text = ev.bridge_text(b)
    for part in ("p0 = 0,1696", "p1 = 0,6070", "[0,7205; 1]", "am Auftrag 0,7205", "an der Uhrzeit 0,7287", "neuer Seed 0,8304", "60,7 %"):
        assert part in text
    assert b.job == pytest.approx(b.lo, abs=1e-12) and b.hi == pytest.approx(1, abs=1e-12)
    assert b.lo <= b.clock <= b.hi and b.lo <= b.new <= b.hi
