"""Presets: Vollständigkeit, gültige Werte, Standard = erstes Preset, die gesuchten Zufalls-Seeds, Permalink-Einrasten."""

import pytest

import gex_algorithm as A
import gex_constants as C
import gex_day as G
import gex_evaluation as ev
import gex_presets as P


def settings_of(name):
    p = C.PRESETS[name]
    return ev.Settings(p["n"], p["d"], p["seed"])


def test_seven_presets_with_help_and_all_keys():
    assert len(C.PRESETS) == 7 and set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_on_the_step():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.snap(spec, preset[key]) == preset[key]


def test_first_preset_is_the_default_setting():
    assert settings_of(next(iter(C.PRESETS))) == ev.Settings()
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_no_two_presets_are_equal():
    values = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(values)) == len(values)


@pytest.mark.parametrize("raw, expected", [(5, 6), (6, 6), (7, 6), (9, 8), (40, 40), (41, 40), (1000, 40), (-3, 6), (39, 38)])
def test_permalink_snaps_the_number_of_jobs_to_even_values(raw, expected):
    assert P.snap(P.SETTING_SPECS["n_slider"], raw) == expected


def test_default_seed_is_the_smallest_whose_day_has_both_answers_at_the_job():
    def both(seed):
        rows = G.day_rows(A.STANDARD, G.observed_day(A.STANDARD, seed, 8), 2)
        return {r.on_time_job for r in rows} == {0, 1}

    assert both(C.DEFAULT_SEED) and not any(both(s) for s in range(C.DEFAULT_SEED))


def test_two_verdicts_preset_shows_the_example_day_and_is_the_smallest_such_seed():
    target = (2, 2, 2, 2, 2, 2, 3, 3)
    assert G.observed_day(A.STANDARD, C.SEED_TWO_VERDICTS, 8) == target
    assert not any(G.observed_day(A.STANDARD, s, 8) == target for s in range(C.SEED_TWO_VERDICTS))
    rows = ev.day(settings_of("Ein Tag, zwei Urteile")).rows
    last = rows[-1]
    assert (last.job, last.on_time_job, ev.clock_answer_text(last.on_time_clock)) == (8, 0, "92,4 %")


def test_bridge_preset_shows_a_day_with_job_six_late_and_is_the_smallest_such_seed():
    def late6(seed):
        return any(r.job == 6 for r in G.day_rows(A.STANDARD, G.observed_day(A.STANDARD, seed, 6), 2))

    assert late6(C.SEED_BRIDGE) and not any(late6(s) for s in range(C.SEED_BRIDGE))
    assert ev.shows_bridge(settings_of("Ruhiger Tag aus Stück 1"))
    assert ev.day(settings_of("Ruhiger Tag aus Stück 1")).rows[-1].job == 6


PRESET_NUMBERS = {
    "Eine Schicht, Ausfall 2": ("75,7 %", "76,4 %", "85,5 %"),
    "Ausfall ohne Wirkung": ("0,0 %", "0,0 %", "84,1 %"),
    "Lange Schicht": ("36,0 %", "37,0 %", "70,8 %"),
    "Kurzer Ausfall": ("56,2 %", "62,4 %", "85,1 %"),
    "Langer Ausfall: wenig Unterschied": ("83,6 %", "83,6 %", "85,1 %"),
    "Ein Tag, zwei Urteile": ("75,7 %", "76,4 %", "85,5 %"),
    "Ruhiger Tag aus Stück 1": ("80,3 %", "80,8 %", "87,7 %"),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_shows_the_numbers_of_its_help_text(name):
    settings = settings_of(name)
    s = ev.shares(ev.per_job(settings.D), settings.n)
    assert (ev.pct(s.job), ev.pct(s.clock), ev.pct(s.new)) == PRESET_NUMBERS[name]


def test_help_texts_quote_numbers_that_are_computed():
    for name, text in C.PRESET_HELP.items():
        settings = settings_of(name)
        s = ev.shares(ev.per_job(settings.D), settings.n)
        if name in ("Eine Schicht, Ausfall 2", "Lange Schicht", "Kurzer Ausfall", "Langer Ausfall: wenig Unterschied"):
            for value in (s.job, s.clock, s.new):
                assert ev.pct_value(value) in text, (name, ev.pct_value(value))
    assert ev.pct(ev.shares(ev.per_job(0), 8).new) in C.PRESET_HELP["Ausfall ohne Wirkung"]
    s = ev.shares(ev.per_job(4), 8)
    assert f"{ev.de(100 * (s.new - s.job))} Punkte" in C.PRESET_HELP["Langer Ausfall: wenig Unterschied"]
    gaps = {D: abs(ev.shares(ev.per_job(D), 8).clock - ev.shares(ev.per_job(D), 8).job) for D in range(5)}
    assert max(gaps, key=gaps.get) == 1                       # „bei D = 1 am weitesten auseinander (8 Aufträge)“
