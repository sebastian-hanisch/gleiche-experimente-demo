"""PDF-Export: erzeugt für jedes Preset und die Ränder ein PDF mit den Kernzahlen und der Leitfrage (nur Latin-1-Zeichen)."""

import re
import zlib

import pytest

import gex_constants as C
import gex_evaluation as ev
import gex_pdf_export as PDF


def pdf_text(data: bytes) -> str:
    """Alle Textstücke aus den komprimierten Seitenströmen."""
    out = []
    for stream in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            content = zlib.decompress(stream)
        except zlib.error:
            continue
        for piece in re.findall(rb"\((.*?)(?<!\\)\) Tj", content, re.S):
            out.append(piece.replace(b"\\(", b"(").replace(b"\\)", b")").replace(b"\\\\", b"\\").decode("latin-1"))
    return " ".join(out)


def build(settings: ev.Settings) -> str:
    pj = ev.per_job(settings.D)
    s = ev.shares(pj, settings.n)
    bridge = ev.bridge_text(ev.bridge(pj)) if ev.shows_bridge(settings) else None
    data = PDF.report(settings, s, ev.day(settings), bridge)
    assert data.startswith(b"%PDF")
    return pdf_text(data)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_report_for_every_preset_contains_the_question_and_the_numbers(name):
    p = C.PRESETS[name]
    settings = ev.Settings(p["n"], p["d"], p["seed"])
    text = flat(build(settings))
    s = ev.shares(ev.per_job(settings.D), settings.n)
    assert C.LEITFRAGE.split(":")[0] in text and "Auswahl?" in text
    for value in (s.job, s.clock, s.new):
        assert ev.pct(value) in text
    assert f"Zufalls-Seed {settings.seed}" in text
    assert "ausgedachten Modell" in text
    assert ("Nur Auftrag 6" in text) == (name == "Ruhiger Tag aus Stück 1")
    assert "?" not in PDF.latin1("„Gegenteil“ – … − ‚x‘")          # keine Ersatzfragezeichen für übliche Zeichen


@pytest.mark.parametrize("n, D", [(6, 0), (6, 4), (40, 0), (40, 4)])
def test_report_at_the_slider_edges(n, D):
    assert "Gleiche Experimente" in build(ev.Settings(n, D, C.SEED_MAX))


def test_report_without_late_jobs():
    for seed in range(2000):
        settings = ev.Settings(6, 0, seed)
        if not ev.day(settings).rows:
            assert "kein Auftrag zu spät" in flat(build(settings))
            return
    pytest.fail("kein Tag ohne Verspätung gefunden")


def test_table_rows_use_words_not_numbers_for_the_same_job_answer():
    rows = PDF.table_rows(ev.day(ev.Settings(8, 2, C.SEED_TWO_VERDICTS)).rows)
    assert rows[-1][:4] == ("8", "nein", "92,4 %", "79,0 %")
    assert rows[-1][4] == "das Gegenteil überwiegt"
