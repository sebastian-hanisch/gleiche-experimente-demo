"""Randfälle: kürzeste Schicht, Schichten ohne Ausfall-Auftrag, niemand oder jeder zu spät, Gleichstände."""

from fractions import Fraction

import pytest

import gex_algorithm as A
import gex_constants as C
import gex_couplings as K
import gex_day as G
import gex_evaluation as ev

F = Fraction


@pytest.mark.parametrize("n", [1, 2])
def test_shift_shorter_than_the_outage_job_is_not_affected(n):
    assert A.late_probs(A.STANDARD, n, 4) == A.late_probs(A.STANDARD, n, 0)
    p = A.late_probs(A.STANDARD, n, 0)
    assert list(K.clock(A.STANDARD, n, 4).harmed) == pytest.approx([0] * n, abs=1e-15)
    assert A.harmed_job(p, p) == [0] * n


def test_one_job_alone_is_never_late_with_the_page_deadline():
    assert A.late_probs(A.STANDARD, 1, 0) == [0]
    assert A.share([0], [0]) is None


def test_flow_exactly_equal_to_the_deadline_is_on_time():
    assert not A.is_late(A.STANDARD, 3) and A.is_late(A.STANDARD, 4)
    steps = A.schedule(A.STANDARD, (3, 2), 0)
    assert (steps[1].flow, steps[1].late) == (3, False)


def test_huge_deadline_means_no_one_is_late_and_the_share_is_undefined():
    model = A.Model(deadline=1000)
    p0, p1 = A.late_probs(model, 8, 0), A.late_probs(model, 8, 4)
    assert sum(p1) == 0
    assert A.share(A.harmed_job(p0, p1), p1) is None
    assert A.share_bounds(p0, p1) == (None, None)


def test_undefined_share_gives_a_message_instead_of_a_number():
    pj = ev.PerJob(2, (0,) * 40, (0,) * 40, (0,) * 40, (0,) * 40, (0,) * 40, (0,) * 40, (0,) * 40, (0,) * 40)
    s = ev.shares(pj, 8)
    assert s.job is None and s.clock is None and s.new is None
    for kind, text in (ev.verdict_core(s), ev.verdict_bounds(s), ev.verdict_long(s, s),
                       ev.verdict_stream(True, 2, 8, None, None)):
        assert kind == "warning" and text == ev.NO_LATE
    assert ev.pct(None) == "nicht definiert"


def test_deadline_zero_makes_everyone_late_and_leaves_nothing_to_attribute():
    model = A.Model(deadline=0)
    p0, p1 = A.late_probs(model, 6, 0), A.late_probs(model, 6, 2)
    assert p0 == pytest.approx([1] * 6) and p1 == pytest.approx([1] * 6)
    assert A.share(A.harmed_job(p0, p1), p1) == pytest.approx(0, abs=1e-12)
    assert A.share_bounds(p0, p1) == (pytest.approx(0, abs=1e-12), pytest.approx(0, abs=1e-12))
    assert A.share(K.clock(model, 6, 2).harmed, p1) == pytest.approx(0, abs=1e-12)


def test_no_late_job_on_the_shown_day_gives_a_message():
    rows = G.day_rows(A.STANDARD, (1,) * 8, 0)
    assert rows == []
    kind, text = ev.verdict_day(2, rows)
    assert kind == "info" and "kein Auftrag zu spät" in text
    assert ev.shown_job(rows) is None


def test_exactly_one_half_is_its_own_category():
    two = A.Model(durations=(1, 3), probs=(0.5, 0.5), gap=2, deadline=3, outage_job=2)
    row = G.day_rows(two, (3, 3), 1)[-1]
    assert row.on_time_clock == F(1, 2) and row.category == "halb"
    assert G.category(1, F(1, 2)) == "halb" and G.category(0, F(0)) == "gleich" and G.category(1, F(1)) == "gleich"
    assert G.category(0, F(499999, 1000000)) == "offen" and G.category(0, F(500001, 1000000)) == "gegenteil"
    assert G.category(1, F(500001, 1000000)) == "offen" and G.category(1, F(499999, 1000000)) == "gegenteil"


@pytest.mark.parametrize("q, index", [(F(0), 0), (F(1, 100), 1), (F(1, 10), 1), (F(11, 100), 2), (F(499, 1000), 5),
                                      (F(1, 2), 6), (F(501, 1000), 7), (F(6, 10), 7), (F(95, 100), 11), (F(1), 12)])
def test_histogram_classes(q, index):
    assert G.hist_bin(q) == index
    assert len(G.HIST_LABELS) == 13


def test_integer_weights_of_the_page_distribution():
    assert G.integer_weights(A.STANDARD) == ((3, 5, 2), 10)


def test_clock_answer_text_only_shows_0_or_100_percent_when_exact():
    assert ev.clock_answer_text(F(0)) == "0 %" and ev.clock_answer_text(F(1)) == "100 %"
    assert ev.clock_answer_text(F(231, 250)) == "92,4 %"
    assert ev.clock_answer_text(F(1, 100000)) == "0,001 %"
    assert ev.clock_answer_text(1 - F(1, 100000)) == "99,999 %"
    assert ev.clock_answer_text(1 - F(1, 10 ** 20)).startswith("über 99,9")
    assert ev.clock_answer_text(F(1, 10 ** 20)).startswith("unter 0,0")


def test_extreme_slider_positions():
    for n in (C.N_MIN, C.N_MAX):
        for D in (C.D_MIN, C.D_MAX):
            settings = ev.Settings(n, D, C.SEED_MAX)
            day = ev.day(settings)
            assert len(day.durations) == n
            s = ev.shares(ev.per_job(D), n)
            assert s.job is not None and 0 <= s.job <= 1 + 1e-12
