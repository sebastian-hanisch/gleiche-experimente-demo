"""PDF-Bericht zur aktuellen Einstellung (fpdf2, nur Kernschriften: Zeichen außerhalb von Latin-1 werden ersetzt)."""

from fpdf import FPDF

import gex_constants as C
import gex_day as G
import gex_evaluation as ev

ERSATZ = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "…": "...", "→": "->",
          "≤": "<=", "≥": ">=", "·": "*"}

NOTE = ("Alle Werte stammen aus einem ausgedachten Modell (eine Maschine, Reihenfolge nach Ankunft, Ankunft alle 2 Zeiteinheiten, "
        "Dauer 1, 2 oder 3 mit 0,3 / 0,5 / 0,2, zu spät bei Durchlaufzeit über 3, Ausfall als Stillstand vor Auftrag 3). "
        "Keine Haftungs-, Rechts- oder Betriebsaussage.")


def latin1(text: str) -> str:
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def plain(text: str) -> str:
    return text.replace("**", "")


def table_rows(rows: list) -> list:
    """Die Tabelle je verspätetem Auftrag als Text (Auftrag, am Auftrag, an der Uhrzeit, neuer Seed, Urteil)."""
    return [(str(r.job), "ja" if r.on_time_job else "nein", ev.clock_answer_text(r.on_time_clock), ev.pct(r.on_time_new),
             G.CATEGORY_TEXT[r.category]) for r in rows]


def report(settings: ev.Settings, s: ev.Shares, day: ev.Day, bridge_line: str | None = None) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def line(text, size=10, style="", gap=0.0, height=5.5):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, height, latin1(text), new_x="LMARGIN", new_y="NEXT")
        if gap:
            pdf.ln(gap)

    line("Gleiche Experimente, andere Ursache", 15, "B", 1, 8)
    line(f"Leitfrage der Reihe: {C.LEITFRAGE}", 10, "I", 2)
    line(f"Einstellung: {settings.n} Aufträge, Ausfalldauer D = {settings.D}, Frist 3, Zufalls-Seed {settings.seed}.", gap=2)
    line("Anteil durch den Ausfall (unter den mit Ausfall verspäteten Aufträgen, jeder verspätete Auftrag zählt):", 11, "B")
    line(f"am Auftrag {ev.pct(s.job)}, an der Uhrzeit {ev.pct(s.clock)}, neuer Seed {ev.pct(s.new)}")
    line(f"Verspätete Aufträge im Mittel: {ev.pct(s.mean_p0)} ohne, {ev.pct(s.mean_p1)} mit Ausfall (in jeder Gegenwelt gleich).", gap=1)
    line(plain(ev.verdict_core(s)[1]), gap=1)
    line(plain(ev.verdict_bounds(s)[1]), gap=2)
    if bridge_line:
        line(plain(bridge_line), gap=2)
    line("Der gezeigte Tag (beobachtet mit Ausfall)", 11, "B")
    line("Dauern je Auftrag: " + ", ".join(str(d) for d in day.durations), gap=1)
    rows = table_rows(day.rows)
    if rows:
        line("Je verspätetem Auftrag: Wäre er ohne Ausfall pünktlich gewesen?")
        widths = (16, 24, 28, 24, 62)
        header = ("Auftrag", "am Auftrag", "an der Uhrzeit", "neuer Seed", "Urteil")
        for cells, style in [(header, "B")] + [(r, "") for r in rows]:
            pdf.set_font("Helvetica", style, 9)
            for width, cell in zip(widths, cells):
                pdf.cell(width, 5, latin1(cell), border=1)
            pdf.ln(5)
        pdf.ln(2)
    line(plain(ev.verdict_day(settings.D, day.rows)[1]), gap=3)
    line(NOTE, 9, "I")
    return bytes(pdf.output())
