"""End-to-end mit Streamlits AppTest: jeder Button, jeder Regler an den Rändern (einzeln und kombiniert), jedes Preset mit den
erwarteten Verdikt-Zeilen, die Regler der Experimente, Permalink und PDF-Knopf."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gex_constants as C
import gex_evaluation as ev

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def messages(at) -> list:
    return [e.value for kind in ("success", "info", "warning", "error") for e in getattr(at, kind)]


def metric(at, label) -> str:
    return next(m.value for m in at.metric if m.label == label)


def test_app_loads_without_exception_and_shows_the_leading_question():
    at = _fresh_app()
    text = " ".join(m.value for m in at.markdown)
    assert C.LEITFRAGE in text
    assert "So funktioniert die Gegenwelt" in [e.label for e in at.expander]


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert len(labels) >= len(C.PRESETS) + 1
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
@pytest.mark.parametrize("D", [C.D_MIN, C.D_MAX])
def test_slider_edges_combined(n, D):
    at = _fresh_app()
    at.sidebar.slider(key="n_slider").set_value(n)
    at.sidebar.slider(key="d_slider").set_value(D)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    for seed in (0, C.SEED_MAX):
        at.sidebar.number_input(key="seed_input").set_value(seed).run()
        assert not at.exception, [str(e) for e in at.exception]
    s = ev.shares(ev.per_job(D), n)
    assert metric(at, "neuer Seed") == ev.pct(s.new) and metric(at, "am Auftrag") == ev.pct(s.job)


def expected_lines(name) -> list:
    """Je Preset die Verdikt-Zeilen, die auf der Seite stehen müssen (Teilstrings)."""
    return {
        "Eine Schicht, Ausfall 2": [
            "75,7 / 76,4 / 85,5 % (am Auftrag / an der Uhrzeit / neuer Seed)",
            "zwischen 75,7 % und 100,0 %",
            "von 80,3 % (6 Aufträge) auf 75,7 % (8 Aufträge)",
            "75,72 gegen 76,38 %", "13,2 % der Paare",
            "Anteil 75,7 %. Jeder Auftrag hat in beiden Welten dieselbe Ziehung",
        ],
        "Ausfall ohne Wirkung": [
            "Zwei Gegenwelten melden 0", "84,1 %", "0 bis 100 %", "bleiben bei jeder Länge 0",
            "Kein Unterschied, an keinem Tag", "die Nullprobe besteht", "nein, an jedem Tag",
        ],
        "Lange Schicht": [
            "36,0 / 37,0 / 70,8 %", "ist nicht gezeigt", "auf 36,0 % (40 Aufträge), mit neuem Seed von 87,7 auf 70,8 %",
        ],
        "Kurzer Ausfall": ["56,2 / 62,4 / 85,1 %", "Abstand 6,22 Punkte", "32,8 % der Paare"],
        "Langer Ausfall: wenig Unterschied": ["innerhalb von 1,5 Punkten (83,6 / 83,6 / 85,1 %)", "zwischen 83,6 % und 88,5 %"],
        "Ein Tag, zwei Urteile": ["am Auftrag **nein**, an der Uhrzeit 92,4 % ja, neuer Seed 79,0 % ja (das Gegenteil überwiegt)"],
        "Ruhiger Tag aus Stück 1": [
            "Nur Auftrag 6", "p0 = 0,1696, p1 = 0,6070; zulässig [0,7205; 1]; am Auftrag 0,7205, an der Uhrzeit 0,7287, neuer Seed 0,8304",
            "Ausgangspunkt der Kurve", "80,3 / 80,8 / 87,7 %",
        ],
    }[name]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_shows_its_verdict_lines(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    joined = "\n".join(messages(at))
    for part in expected_lines(name):
        assert part in joined, (name, part)
    assert ("Nur Auftrag 6" in joined) == (name == "Ruhiger Tag aus Stück 1")


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_with_the_shifted_stream_and_the_null_test(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    at.radio(key="build_radio").set_value(C.BUILD_SHIFTED).run()
    assert not at.exception
    p = C.PRESETS[name]
    s = ev.shares(ev.per_job(p["d"]), p["n"])
    expected = ev.verdict_stream(True, p["d"], p["n"], s.shifted, s.job)[1]
    assert expected in messages(at)
    if name == "Ruhiger Tag aus Stück 1":
        assert "Derselbe Anteil wie mit Bindung (80,32 %)" in expected
    at.toggle(key="null_toggle").set_value(True).run()
    assert not at.exception
    zero = ev.shares(ev.per_job(0), p["n"])
    assert ev.verdict_stream(True, 0, p["n"], zero.shifted, zero.job)[1] in messages(at)
    assert metric(at, "Anteil durch den Ausfall, gewählte Bauart (D = 0)") == ev.pct(zero.shifted, 2)


def test_null_test_toggle_changes_only_experiment_four():
    at = _fresh_app()
    before = (metric(at, "am Auftrag"), metric(at, "neuer Seed"))
    at.radio(key="build_radio").set_value(C.BUILD_SHIFTED).run()
    at.toggle(key="null_toggle").set_value(True).run()
    assert (metric(at, "am Auftrag"), metric(at, "neuer Seed")) == before
    assert any("obwohl er nichts tut" in m for m in messages(at))
    assert "37,52 %" == metric(at, "Anteil durch den Ausfall, gewählte Bauart (D = 0)")


def test_experiment_three_always_uses_eight_jobs():
    at = _fresh_app()
    at.sidebar.slider(key="n_slider").set_value(30).run()
    assert metric(at, "am Auftrag, im Mittel") == "75,72 %" and metric(at, "an der Uhrzeit, im Mittel") == "76,38 %"
    assert any("immer mit 8 Aufträgen" in c.value for c in at.caption)


def test_kernfrage_one_metrics():
    at = _fresh_app()
    assert (metric(at, "Zu spät ohne Ausfall"), metric(at, "Zu spät mit Ausfall"), metric(at, "Netto durch den Ausfall")) == (
        "11,9 %", "48,9 %", "37,0 Punkte")


def test_permalink_is_clamped_and_snapped():
    at = _fresh_app({"n": "39", "d": "9", "seed": "540"})
    assert at.sidebar.slider(key="n_slider").value == 38
    assert at.sidebar.slider(key="d_slider").value == 4
    assert at.sidebar.number_input(key="seed_input").value == 540
    at = _fresh_app({"n": "abc", "d": "-2", "seed": "99999999"})
    assert at.sidebar.slider(key="n_slider").value == C.DEFAULT_N
    assert at.sidebar.slider(key="d_slider").value == 0
    assert at.sidebar.number_input(key="seed_input").value == C.SEED_MAX


def test_new_day_button_changes_only_the_seed():
    at = _fresh_app()
    before = metric(at, "neuer Seed")
    button = next(b for b in at.sidebar.button if b.label.startswith("🎲"))
    assert at.sidebar.button[-1].label == button.label                     # letztes Element der Seitenleiste
    button.click().run()
    assert metric(at, "neuer Seed") == before and at.sidebar.slider(key="n_slider").value == C.DEFAULT_N


def test_pdf_download_button_is_present():
    at = _fresh_app()
    buttons = at.get("download_button")
    assert len(buttons) == 1 and "PDF" in buttons[0].proto.label


def test_page_has_four_experiments_limits_and_formulas():
    at = _fresh_app()
    heads = [h.value for h in at.subheader]
    assert [h for h in heads if h.startswith("🔬")] == [
        "🔬 Experiment 1: Was lassen die Daten offen?", "🔬 Experiment 2: Die lange Schicht",
        "🔬 Experiment 3: Auftrag oder Uhrzeit", "🔬 Experiment 4: Gleicher Zufalls-Seed, andere Welt"]
    assert "🚧 Wo die Annahmen enden" in heads
    assert at.expander[-1].label == "📐 Mathematische Formulierung"
