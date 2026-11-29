"""Jede Zahl der README wird hier nachgerechnet; geprüft wird auch, dass die README genau diese Zahl nennt.

Alle Werte sind exakte Rechnungen in Gleitkomma (kein Zufall); verglichen wird die gerundete deutsche Schreibweise."""

import itertools
from fractions import Fraction
from pathlib import Path

import pytest

import gex_algorithm as A
import gex_constants as C
import gex_couplings as K
import gex_day as G
import gex_evaluation as ev
import gex_oracle_helpers as H

F = Fraction
ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
M = A.STANDARD


def in_readme(*parts):
    missing = [p for p in parts if p not in README]
    assert not missing, missing


def n2(x):
    return ev.pct(x, 2)


@pytest.fixture(scope="module")
def per_job():
    return {D: ev.per_job(D) for D in C.D_VALUES}


def sh(per_job, n, D):
    return ev.shares(per_job[D], n)


def test_headline_numbers(per_job):
    long = sh(per_job, 40, 2)
    assert (ev.pct(long.job), ev.pct(long.new)) == ("36,0 %", "70,8 %")
    assert ev.pct(sh(per_job, 8, 0).new) == "84,1 %"
    in_readme("36,0 % „am Auftrag“ und 70,8 % mit neuem Seed", "84,1 % der Verspäteten")


def test_table_of_shares(per_job):
    for n in (6, 8, 12, 20, 30, 40):
        s = sh(per_job, n, 2)
        in_readme(f"| {n} | {n2(s.job)} | {n2(s.clock)} | {n2(s.new)} | {n2(s.shifted)} |")
    for n, expected in ((8, "11,88 → 48,91 %"), (40, "29,17 → 45,58 %")):
        s = sh(per_job, n, 2)
        assert f"{ev.pct_value(s.mean_p0, 2)} → {ev.pct(s.mean_p1, 2)}" == expected
        in_readme(f"{n} Aufträge {expected}")
    assert min(100 * (sh(per_job, 6, D).job - sh(per_job, n, D).job) for D in (1, 2, 3, 4) for n in range(8, 41, 2)) >= 2.2
    assert min(100 * (sh(per_job, 6, D).new - sh(per_job, n, D).new) for D in (1, 2, 3, 4) for n in range(8, 41, 2)) >= 2.2
    in_readme("mindestens 2,2 Punkte")


def test_monotonicity_count():
    pairs = 3 ** 8 * 8 * len(range(7))
    assert pairs == 367_416 and 3 ** 8 == 6561
    violations = 0
    for D in range(7):
        for durs in itertools.product((1, 2, 3), repeat=8):
            a, b = H.finishes(M, durs, 0), H.finishes(M, durs, D)
            violations += any(y < x for x, y in zip(a, b))
    assert violations == 0
    in_readme("367 416 Paare", "300 Zufallsfälle")


def test_bounds_numbers(per_job):
    s2, s0 = sh(per_job, 8, 2), sh(per_job, 8, 0)
    assert n2(s2.lo) == "75,72 %" and s2.hi == pytest.approx(1, abs=1e-12)
    assert (s0.lo, round(s0.hi, 12)) == (0, 1)
    assert (n2(sh(per_job, 8, 3).hi), n2(sh(per_job, 8, 4).hi)) == ("97,02 %", "88,50 %")
    assert sum(sh(per_job, n, D).hi < 1 - 1e-9 for n in C.N_VALUES for D in (3, 4)) == 36
    for D in (0, 1, 2):
        assert all(sh(per_job, n, D).hi == pytest.approx(1, abs=1e-12) for n in C.N_VALUES)
    in_readme("75,72 bis 100 % zulässig, bei D = 0 0 bis 100 %", "97,02 und 88,50 %", "in allen 36 Stellungen", "höchstens 2/3",
              "6 bis 14 Aufträgen (gerade)", "Ab 16 Aufträgen ist das **nicht gezeigt**")
    assert C.JOINT_UPPER_MAX_N == 14


def test_new_seed_numbers(per_job):
    values = [sh(per_job, n, 0) for n in (6, 8, 12, 20, 30, 40)]
    assert " / ".join(ev.pct_value(s.new, 2) for s in values) == "87,10 / 84,05 / 79,57 / 74,00 / 69,95 / 67,36"
    assert all(s.job == 0 and abs(s.clock) < 1e-15 for s in values)
    p0 = A.late_probs(M, 40, 0)
    assert p0[0] == 0
    for last, low, high in ((8, "79,0", "96,0"), (40, "61,1", "96,0")):
        answers = [1 - p for p in p0[1:last]]
        assert (ev.pct_value(min(answers)), ev.pct_value(max(answers))) == (low, high)
    in_readme("87,10 / 84,05 / 79,57 / 74,00 / 69,95 / 67,36 %", "zwischen 79,0 und 96,0 %", "zwischen 61,1 und 96,0 %")


def test_forty_eight_cells():
    harmed_gaps, d1, rest = [], [], []
    for n in (8, 20, 40):
        for deadline in (2, 3, 4, 5):
            model = A.Model(deadline=deadline)
            p0 = A.late_probs(model, n, 0)
            for D in (1, 2, 3, 4):
                p1 = A.late_probs(model, n, D)
                clock = K.clock(model, n, D).harmed
                job = A.harmed_job(p0, p1)
                harmed_gaps.append(100 * abs(sum(clock) - sum(job)) / n)
                gap = 100 * (A.share(clock, p1) - A.share(job, p1))
                assert gap > 0                                      # an der Uhrzeit im Mittel nicht unter am Auftrag
                (d1 if D == 1 else rest).append(gap)
    assert len(d1) == 12 and len(rest) == 36
    assert ev.de(max(harmed_gaps), 2) == "2,65"
    assert (ev.de(min(d1), 2), ev.de(max(d1), 2), sum(g > 2.7 for g in d1)) == ("1,77", "6,22", 10)
    assert (ev.de(min(rest), 2), ev.de(max(rest), 2), sum(g > 2.7 for g in rest)) == ("0,02", "1,14", 0)
    in_readme("48 Zellen", "höchstens 2,65 Punkte", "zwischen 1,77 und 6,22 Punkte", "(10 Zellen über 2,7)", "zwischen 0,02 und 1,14")


def test_largest_gap_of_a_single_job_in_the_48_cells():
    """Je einzelnem Auftrag (nicht im Zellmittel). Kein Auftrag hängt an späteren, deshalb enthält die Schicht mit 40 die kürzeren.
    Der größte Fall wird zusätzlich mit der vorwärts laufenden Aufzählung in Brüchen nachgerechnet."""
    gaps = {}
    for deadline in (2, 3, 4, 5):
        model = A.Model(deadline=deadline)
        p0 = A.late_probs(model, 40, 0)
        for D in (1, 2, 3, 4):
            p1 = A.late_probs(model, 40, D)
            pairs = zip(K.clock(model, 40, D).harmed, A.harmed_job(p0, p1))
            for job, (clock, same) in enumerate(pairs, start=1):
                gaps[(deadline, D, job)] = 100 * abs(clock - same)
    worst = max(gaps, key=gaps.get)
    assert worst == (2, 1, 4) and ev.de(gaps[worst], 2) == "4,50"
    exact = A.Model(durations=(1, 2, 3), probs=(F(3, 10), F(5, 10), F(2, 10)), deadline=2)
    same = H.brute_marginals(exact, 4, 1)[3] - H.brute_marginals(exact, 4, 0)[3]
    clock = H.lazy_clock(exact, 4, 1)[0][3]
    assert (ev.pct(same, 2), ev.pct(clock, 2), ev.pct(clock - same, 2)) == ("29,86 %", "34,36 %", "4,50 %")
    in_readme("bis zu 4,50 Punkte (Frist 2, D = 1, Auftrag 4: harmed am Auftrag 29,86 %, an der Uhrzeit 34,36 %)")


def test_single_day_numbers():
    stats = {D: G.all_days(M, 8, D) for D in range(5)}
    s = stats[2]
    assert [n2(x) for x in (s.open_share, s.far_share, s.opposite_share, s.days_opposite)] == [
        "85,92 %", "47,65 %", "13,23 %", "35,57 %"]
    assert " / ".join(ev.pct_value(stats[D].opposite_share, 2) for D in (1, 2, 3, 4)) == "32,75 / 13,23 / 16,04 / 12,26"
    assert stats[0].opposite_share == 0 and stats[0].days_opposite == 0
    row = G.day_rows(M, (2, 2, 2, 2, 2, 2, 3, 3), 2)[-1]
    assert row.on_time_clock == F(231, 250) and ev.pct(row.on_time_new) == "79,0 %"
    day = (2, 3, 3, 1, 1, 3, 3, 1)
    last = G.day_rows(M, day, 2)[-1]
    assert (last.on_time_job, last.on_time_clock) == (1, 0)
    weight = 1.0
    for d in day:
        weight *= {1: 0.3, 2: 0.5, 3: 0.2}[d]
    assert f"{weight / 1e-5:.1f}" == "2.2"
    full = total = 0.0
    p0 = A.late_probs(M, 8, 0)
    for w, durs in H.weighted_days(H.standard_exact(), 8):
        for r in G.day_rows(M, durs, 2, p0):
            total += float(w)
            full += float(w) * (abs(r.on_time_clock - r.on_time_job) == 1)
    assert 0 < full / total < 0.00005
    in_readme("85,92 %", "47,65 %", "13,23 %", "35,57 %", "32,75 / 13,23 / 16,04 / 12,26 %", "231/250 = 92,4 %", "neuer Seed 79,0 %",
              "2,2·10⁻⁵", "bei 8 Aufträgen und D = 2 weniger als 0,005 %")


def test_shifted_stream_numbers(per_job):
    for n, zero, two in ((6, "42,72 %", None), (8, "37,52 %", "+0,08"), (20, "23,60 %", "+1,92"), (40, "17,48 %", "+4,60")):
        assert n2(sh(per_job, n, 0).shifted) == zero
        gap = 100 * (sh(per_job, n, 2).shifted - sh(per_job, n, 2).job)
        if two is None:
            assert abs(gap) < 1e-9
            in_readme(f"| {n} | {zero} | exakt gleich |")
        else:
            assert "+" + ev.de(gap, 2) == two
            in_readme(f"| {n} | {zero} | {two} Punkte |")
    early = []
    for n in (8, 20, 40):
        p0 = A.late_probs(M, n, 0)
        early.append(ev.pct_value(A.share(K.shifted_stream(M, n, 0, shift_from=1).harmed, p0), 2))
    assert " / ".join(early) == "35,73 / 22,36 / 16,86"
    in_readme("35,73 / 22,36 / 16,86 %")
    gaps = {(n, D): 100 * (sh(per_job, n, D).shifted - sh(per_job, n, D).job) for n in C.N_VALUES for D in (1, 2, 3, 4)}
    assert min(gaps.values()) > -1e-9 and ev.de(max(gaps.values()), 2) == "9,06"
    assert sorted(k for k, v in gaps.items() if abs(v) < 1e-9) == [(6, 2), (6, 3), (6, 4), (8, 4)]
    assert sum(v < 0.1 for v in gaps.values()) == 10
    in_readme("0 bis 9,06 Punkte", "in vier Stellungen", "in zehn")
    other = F(0)
    exact = H.standard_exact()
    for w, stream in H.weighted_days(exact, 7):
        other += w * (list(stream[:6]) != H.shifted_durations(exact, stream, 3))
    assert ev.pct(other) == "96,6 %"
    in_readme("in 96,6 % der Ströme")


def antithetic_bridge():
    """Eigene Rechnung: gemeinsame Zahl in Zehnteln, Welt 0 liest u, die Welt mit Ausfall 1 - u."""
    quantile = (1, 1, 1, 2, 2, 2, 2, 2, 3, 3)
    law = {(0, 0): F(1)}
    for i in range(6):
        new = {}
        for (f0, f1), w in law.items():
            for k in range(10):
                key = (max(f0 - 2, 0) + quantile[k], max(f1 - 2, 0) + (2 if i == 2 else 0) + quantile[9 - k])
                new[key] = new.get(key, 0) + w / 10
        law = new
    return sum(w for (f0, f1), w in law.items() if f1 > 3 >= f0) / sum(w for (_, f1), w in law.items() if f1 > 3)


def test_bridge_numbers(per_job):
    exact = H.standard_exact()
    p0, p1 = H.brute_marginals(exact, 6, 0)[-1], H.brute_marginals(exact, 6, 2)[-1]
    assert (p0, p1) == (F(8481, 50000), F(151741, 250000))
    b = ev.bridge(per_job[2])
    assert [ev.de(x, 4) for x in (b.p0, b.p1, b.lo, b.job, b.clock, b.new)] == ["0,1696", "0,6070", "0,7205", "0,7205", "0,7287",
                                                                                "0,8304"]
    assert ev.de(float(antithetic_bridge()), 4) == "0,9794"
    in_readme("8481/50000 = 0,1696", "151741/250000 = 0,6070", "[0,7205; 1]",
              "am Auftrag 0,7205, an der Uhrzeit 0,7287, neuer Seed 0,8304, antithetisch 0,9794")


def test_smallest_example():
    two = ev.TWO_JOBS
    for D, expected in ((1, (F(1, 2), F(3, 4), F(3, 4), F(3, 4), F(1))), (0, (F(0), F(0), F(3, 4), F(1, 2), F(1)))):
        exact = A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=two.gap, deadline=two.deadline, outage_job=two.outage_job)
        job = H.brute_same_job(exact, 2, D)[0]
        clock = H.lazy_clock(exact, 2, D)[0]
        new = H.brute_new_seed(exact, 2, D)[0]
        shifted = H.brute_shifted(exact, 2, D)[0]
        p1 = H.brute_marginals(exact, 2, D)
        anti = F(0)
        late1 = F(0)
        for w, durs in H.weighted_days(exact, 2):
            mirrored = [4 - d for d in durs]
            a, b = H.lates(exact, durs, 0)[1], H.lates(exact, mirrored, D)[1]
            late1 += w * b
            anti += w * (b and not a)
        got = tuple(x[1] / p1[1] for x in (job, clock, new, shifted)) + (anti / late1,)
        # Reihenfolge der README: am Auftrag, an der Uhrzeit, neuer Seed, verschobener Strom, antithetisch
        assert got == expected
    in_readme("am Auftrag 1/2, an der Uhrzeit, neuer Seed und verschobener Strom je 3/4, antithetisch 1",
              "Bei D = 0: 0, 0, 3/4, 1/2, 1", "Ausfall vor Auftrag 2 statt wie im Modell vor Auftrag 3")
    # längere Schichten desselben Beispiels (D = 1): an der Uhrzeit, neuer Seed, verschobener Strom
    exact = A.Model(durations=(1, 3), probs=(F(1, 2), F(1, 2)), gap=two.gap, deadline=two.deadline, outage_job=two.outage_job)
    longer = {}
    for n in (3, 4):
        p1 = H.brute_marginals(exact, n, 1)
        longer[n] = tuple(sum(f(exact, n, 1)[0]) / sum(p1) for f in (H.lazy_clock, H.brute_new_seed, H.brute_shifted))
    assert longer[3] == (F(3, 4), F(3, 4), F(11, 16))
    assert len(set(longer[4])) == 3
    in_readme("Mit drei Aufträgen liegt der verschobene Strom bei 11/16 (an der Uhrzeit und neuer Seed noch 3/4), "
              "mit vier Aufträgen sind alle drei verschieden")


def test_work_counts():
    for n, one, clock, shifted in ((8, 150, 1410, 867), (40, 2790, 143277, 27651)):
        assert A.count_marginal_transitions(M, n, 2) == one
        assert K.clock(M, n, 2).transitions == clock
        assert K.shifted_stream(M, n, 2).transitions == shifted
    in_readme("eine Welt 150 bei 8 und 2 790 bei 40 Aufträgen, an der Uhrzeit 1 410 und 143 277, verschobener Strom 867 und 27 651",
              "143 277 Übergänge")


def test_structure_table_rows_are_in_the_readme():
    in_readme("| zwei gleiche Maschinen, gemeinsame Schlange | 0 | 83,9 % | 83,9 % | 95,4 % | 83,9 % (= am Auftrag) |",
              "| zwei Maschinen mit eigener Schlange, Zuweisung zur kürzeren | 1 848 | 84,8 % | 81,1 % | 94,6 % | 81,1 % |",
              "| eine Maschine, kürzeste Dauer zuerst | 7 797 | 79,0 % | 70,1 % | 88,2 % | 70,1 % |",
              "| eine Maschine, letzte Ankunft zuerst | 5 970 | 72,9 % | 62,1 % | 90,1 % | 64,3 % |",
              "liegt sie bei 62,1 %", "zugleich erreicht, bei 64,3 %", "52 488 Paare")


def test_mean_work_per_arrival_gap_and_limits_of_the_closeness_sentence():
    assert sum(d * p for d, p in zip(M.durations, M.probs)) == pytest.approx(1.9) and M.gap == 2
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "im Mittel 1,9 Zeiteinheiten Arbeit je 2 Zeiteinheiten Ankunftsabstand" in app
    in_readme("im Mittel 1,9 Zeiteinheiten Arbeit je 2 Zeiteinheiten Ankunftsabstand", "in den 36 Zellen höchstens 1,14 Punkte",
              "4,60 Punkte", "ergäbe sich 4,61")


def test_app_and_readme_agree_on_the_structure_sentence():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "am Auftrag 79,0 %, eine andere Kopplung mit denselben Verteilungen je Welt kommt auf 70,1 %" in app


def test_readme_names_the_test_count():
    """Die Zahl in der README stimmt mit der Sammlung überein (siehe tools/readme_test_counts.py im Website-Repo)."""
    in_readme("230 Tests")


def test_no_planning_words_and_no_future_links():
    texts = README + (ROOT / "app.py").read_text(encoding="utf-8") + (ROOT / "gex_constants.py").read_text(encoding="utf-8")
    for word in ("Phase 0", "Vormessung", "Prüfer ", "Korrekturrunde", "Saatwert", "TODO"):
        assert word not in texts, word
    for repo in ("notwendig-hinreichend", "mehrere-ursachen", "verzug-zurechnung", "rekord-ausloeser"):
        assert repo not in texts
