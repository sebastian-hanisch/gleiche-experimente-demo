"""Kennzahlen je Reglerstellung und die Verdikte als reine Funktionen (Art, Text).

Die teuren Teile („an der Uhrzeit“ über die längste Schicht, alle Tage in Experiment 3) werden von der App zwischengespeichert;
die Funktionen hier sind ohne Streamlit aufrufbar. Anteile sind Brüche zwischen 0 und 1 oder None, wenn mit Ausfall keiner
zu spät sein kann."""

from dataclasses import dataclass

import gex_algorithm as A
import gex_constants as C
import gex_couplings as K
import gex_day as G

MODEL = A.STANDARD
SAME_SHARE_TOL = 1e-9            # Anteile, die sich um weniger unterscheiden, sind gleich (nur Rechenrauschen)
CLOSE_POINTS = 2.0               # Kernfrage: „liegen innerhalb von x Punkten“, wenn die Spanne höchstens so groß ist


@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    D: int = C.DEFAULT_D
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class PerJob:
    """Je Auftrag 1..N_MAX: p0, p1 und harmed der Kopplungen (am Auftrag, neuer Seed, an der Uhrzeit, verschobener Strom).
    Weil kein Auftrag von späteren abhängt, gelten die ersten n Einträge für die Schicht mit n Aufträgen."""
    D: int
    p0: tuple
    p1: tuple
    job: tuple
    new: tuple
    clock: tuple
    clock_helped: tuple
    shifted: tuple
    shifted_helped: tuple


def per_job(D: int, n: int = C.N_MAX) -> PerJob:
    p0 = A.late_probs(MODEL, n, 0)
    p1 = A.late_probs(MODEL, n, D)
    clock = K.clock(MODEL, n, D)
    shifted = K.shifted_stream(MODEL, n, D)
    return PerJob(D, tuple(p0), tuple(p1), tuple(A.harmed_job(p0, p1)), tuple(A.harmed_new(p0, p1)),
                  clock.harmed, clock.helped, shifted.harmed, shifted.helped)


@dataclass(frozen=True)
class Shares:
    """Kennzahlen der Schicht mit n Aufträgen. Anteile an den mit Ausfall verspäteten Aufträgen."""
    n: int
    D: int
    job: float | None
    clock: float | None
    new: float | None
    shifted: float | None
    lo: float | None
    hi: float | None
    mean_p0: float          # Anteil verspäteter Aufträge ohne Ausfall (Mittel über die Aufträge)
    mean_p1: float          # mit Ausfall
    netto: float            # mean_p1 - mean_p0, in jeder Kopplung gleich


def shares(pj: PerJob, n: int) -> Shares:
    p0, p1 = pj.p0[:n], pj.p1[:n]
    lo, hi = A.share_bounds(p0, p1)
    mean0, mean1 = sum(p0) / n, sum(p1) / n
    return Shares(n, pj.D, A.share(pj.job, pj.p1, n), A.share(pj.clock, pj.p1, n), A.share(pj.new, pj.p1, n),
                  A.share(pj.shifted, pj.p1, n), lo, hi, mean0, mean1, mean1 - mean0)


def curve(pj: PerJob) -> list:
    """Die drei Anteile und die Verspätungsanteile je Schichtlänge der Reglerwerte."""
    return [shares(pj, n) for n in C.N_VALUES]


@dataclass(frozen=True)
class Bridge:
    """Nur Auftrag 6 bei 6 Aufträgen und D = 2: die Frage aus dem ersten Stück der Reihe."""
    p0: float
    p1: float
    lo: float
    hi: float
    job: float
    clock: float
    new: float


def bridge(pj: PerJob) -> Bridge:
    j = 5                                                       # Auftrag 6
    p0, p1 = pj.p0[j], pj.p1[j]
    lo, hi = A.bounds_per_job([p0], [p1])
    return Bridge(p0, p1, lo[0] / p1, hi[0] / p1, pj.job[j] / p1, pj.clock[j] / p1, pj.new[j] / p1)


def shows_bridge(settings: Settings) -> bool:
    return settings.n == 6 and settings.D == 2


@dataclass(frozen=True)
class Day:
    durations: tuple            # Dauern je Auftrag, beobachtet mit Ausfall
    observed: list              # Step je Auftrag, mit Ausfall
    same_job: list              # Step je Auftrag, ohne Ausfall mit denselben Dauern
    clock: list                 # ClockStep je Auftrag, ohne Ausfall an der Uhrzeit (eine mögliche Ausprägung)
    rows: list                  # DayRow je mit Ausfall verspätetem Auftrag


def day(settings: Settings) -> Day:
    durations = G.observed_day(MODEL, settings.seed, settings.n)
    return Day(durations, A.schedule(MODEL, durations, settings.D), A.schedule(MODEL, durations, 0),
               G.clock_example(MODEL, durations, settings.D, settings.seed), G.day_rows(MODEL, durations, settings.D))


def day_statistics(D: int):
    return G.all_days(MODEL, C.DAY_STATS_N, D)


# --- Zahlen als deutscher Text ---------------------------------------------------------------------------------------------------

def de(x: float, digits: int = 1) -> str:
    """Zahl mit Dezimalkomma; eine auf null gerundete negative Zahl bekommt kein Minus."""
    text = f"{x:.{digits}f}"
    if text.startswith("-") and float(text) == 0:
        text = text[1:]
    return text.replace(".", ",")


def pct(x: float | None, digits: int = 1) -> str:
    return "nicht definiert" if x is None else f"{de(100 * float(x), digits)} %"


def pct_value(x: float, digits: int = 1) -> str:
    """Nur die Prozentzahl ohne Zeichen (für „a / b / c %“)."""
    return de(100 * float(x), digits)


NO_LATE = "Mit Ausfall ist hier kein Auftrag je zu spät: Ein Anteil an den Verspäteten ist nicht definiert."


# --- Verdikte ----------------------------------------------------------------------------------------------------------------------

def verdict_same(s: Shares) -> tuple:
    """Kernfrage 1: Was ist in jeder Gegenwelt gleich?"""
    return "info", (f"{s.n} Aufträge, D = {s.D}: Ohne Ausfall sind {pct(s.mean_p0)} der Aufträge zu spät, mit Ausfall {pct(s.mean_p1)}, "
                    f"netto {de(100 * s.netto)} Punkte. Diese drei Zahlen sind in jeder Gegenwelt gleich: Die ersten beiden folgen aus "
                    "je einer Welt allein, das Netto ist ihre Differenz.")


def verdict_core(s: Shares) -> tuple:
    """Kernfrage 2: Wie viel verursacht der Ausfall?"""
    if s.job is None:
        return "warning", NO_LATE
    if s.D == 0:
        return "warning", (f"{s.n} Aufträge, D = 0: Zwei Gegenwelten melden 0 (am Auftrag, an der Uhrzeit), der neue Seed "
                           f"{pct(s.new)}. Alle drei geben jeder Welt dieselbe Verteilung der Protokolle.")
    values = (s.job, s.clock, s.new)
    spread = 100 * (max(values) - min(values))
    if spread <= CLOSE_POINTS:
        return "info", (f"{s.n} Aufträge, D = {s.D}: Bei dieser Einstellung liegen die drei innerhalb von {de(spread)} Punkten "
                        f"({pct_value(s.job)} / {pct_value(s.clock)} / {pct(s.new)}).")
    return "info", (f"{s.n} Aufträge, D = {s.D}: {pct_value(s.job)} / {pct_value(s.clock)} / {pct(s.new)} (am Auftrag / an der "
                    "Uhrzeit / neuer Seed): je Welt dieselbe Verteilung der Protokolle, verschiedene Antworten.")


def bridge_text(b: Bridge) -> str:
    return (f"**Nur Auftrag 6: die Frage aus dem ersten Stück der Reihe.** p0 = {de(b.p0, 4)}, p1 = {de(b.p1, 4)}; zulässig "
            f"[{de(b.lo, 4)}; {de(b.hi, 4) if b.hi < 1 - SAME_SHARE_TOL else '1'}]; am Auftrag {de(b.job, 4)}, an der Uhrzeit "
            f"{de(b.clock, 4)}, neuer Seed {de(b.new, 4)}. Hier zählen nur die Tage, an denen **Auftrag 6** mit Ausfall zu spät "
            f"ist ({pct(b.p1)} aller Tage). Die Zahlen darüber zählen jeden verspäteten Auftrag.")


def shown_job(rows: list):
    """Der gezeigte Auftrag eines Tages: der letzte mit Ausfall verspätete."""
    return rows[-1] if rows else None


def day_counts(rows: list) -> dict:
    return {c: sum(r.category == c for r in rows) for c in G.CATEGORIES}


def clock_answer_text(q) -> str:
    """Wahrscheinlichkeit q (Fraction) als Text; 0 und 100 % nur, wenn sie genau so sind."""
    if q == 0:
        return "0 %"
    if q == 1:
        return "100 %"
    for digits in range(1, 7):
        text = de(100 * float(q), digits)
        if text not in ("0," + "0" * digits, "100," + "0" * digits):
            return f"{text} %"
    return "über 99,999999 %" if q > 0.5 else "unter 0,000001 %"


def verdict_day(D: int, rows: list) -> tuple:
    """Verdikt unter der Tabelle des gezeigten Tages."""
    last = shown_job(rows)
    if last is None:
        return "info", "An diesem Tag ist mit Ausfall kein Auftrag zu spät: Es gibt nichts zuzurechnen."
    if D == 0:
        return "warning", (f"Ausfall ohne Wirkung (D = 0): Am Auftrag und an der Uhrzeit heißt es bei jedem verspäteten Auftrag nein, "
                           f"an jedem Tag. Der neue Seed nennt für Auftrag {last.job} trotzdem {pct(last.on_time_new)}.")
    counts = day_counts(rows)
    answer = "ja" if last.on_time_job else "nein"
    head = (f"Auftrag {last.job} (der letzte verspätete): am Auftrag **{answer}**, an der Uhrzeit {clock_answer_text(last.on_time_clock)} "
            f"ja, neuer Seed {pct(last.on_time_new)} ja ({G.CATEGORY_TEXT[last.category]}). ")
    parts = ", ".join(f"{counts[c]}-mal „{G.CATEGORY_TEXT[c]}“" for c in G.CATEGORIES if counts[c])
    plural = "Verspäteter Auftrag" if len(rows) == 1 else "Verspätete Aufträge"
    kind = "warning" if counts["gegenteil"] else "info"
    return kind, head + f"{plural} an diesem Tag: {len(rows)}; davon {parts}."


def verdict_bounds(s: Shares) -> tuple:
    """Experiment 1: Was lassen die Daten offen?"""
    if s.job is None:
        return "warning", NO_LATE
    if s.D == 0:
        if s.n <= C.JOINT_UPPER_MAX_N:
            return "warning", (f"{s.n} Aufträge, D = 0: {pct_value(s.lo, 0)} bis {pct(s.hi, 0)}. Die Verteilungen je Welt lassen sogar "
                               "eine Verbindung zu, in der jede Verspätung „durch den wirkungslosen Ausfall“ entsteht.")
        return "warning", (f"{s.n} Aufträge, D = 0: Dass die wirkungslose Störung nichts verursacht, folgt aus den Verteilungen je Welt "
                           f"nicht (neuer Seed: {pct(s.new)}). Je Auftrag sind bis 100 % zulässig; für alle zugleich ist das nicht gezeigt.")
    text = (f"{s.n} Aufträge, D = {s.D}: Jede Kopplung mit diesen Verteilungen je Welt liegt zwischen {pct(s.lo)} und {pct(s.hi)}. "
            "„Am Auftrag“ liegt auf der unteren Grenze: In diesem Modell ist mit Ausfall nie ein Auftrag früher fertig, wenn jeder "
            "seine Dauer behält. ")
    if s.n <= C.JOINT_UPPER_MAX_N:
        text += "Auch die obere Grenze erreicht eine Kopplung für alle Aufträge zugleich."
    else:
        text += "Die obere Grenze ist je Auftrag gebildet; ob eine Kopplung sie für alle zugleich erreicht, ist nicht gezeigt."
    return "info", text


def verdict_long(start: Shares, s: Shares) -> tuple:
    """Experiment 2: Die lange Schicht. `start` gehört zur kürzesten Schicht (6 Aufträge) bei demselben D."""
    if s.job is None:
        return "warning", NO_LATE
    if s.D == 0:
        return "warning", (f"D = 0: „Am Auftrag“ und „an der Uhrzeit“ bleiben bei jeder Länge 0, der neue Seed meldet {pct(s.new)} "
                           f"({s.n} Aufträge).")
    if s.n == C.N_MIN:
        return "info", (f"{s.n} Aufträge, D = {s.D}: Ausgangspunkt der Kurve (am Auftrag {pct(s.job)}, neuer Seed {pct(s.new)}).")
    word_job = "sinkt" if s.job < start.job else "steigt"
    both = "sinkt" if s.new < start.new else "steigt"
    if word_job == "sinkt" and both == "sinkt":
        return "info", (f"D = {s.D}: Am Auftrag sinkt der Anteil des einen Ausfalls von {pct(start.job)} ({start.n} Aufträge) auf "
                        f"{pct(s.job)} ({s.n} Aufträge), mit neuem Seed von {pct_value(start.new)} auf {pct(s.new)}.")
    return "warning", (f"D = {s.D}: von {start.n} auf {s.n} Aufträge am Auftrag von {pct(start.job)} auf {pct(s.job)}, mit neuem "
                       f"Seed von {pct(start.new)} auf {pct(s.new)}.")


def verdict_clock(stats) -> tuple:
    """Experiment 3: Auftrag oder Uhrzeit (immer 8 Aufträge, alle Tage)."""
    if stats.share_job is None:
        return "warning", NO_LATE
    if stats.D == 0:
        return "info", f"{stats.n} Aufträge, D = 0: Kein Unterschied, an keinem Tag (am Auftrag und an der Uhrzeit 0)."
    gap = 100 * abs(stats.share_clock - stats.share_job)
    return "info", (f"{stats.n} Aufträge, D = {stats.D}: Im Mittel {pct_value(stats.share_job, 2)} gegen {pct(stats.share_clock, 2)} "
                    f"(am Auftrag gegen an der Uhrzeit, Abstand {de(gap, 2)} Punkte). Bei {pct(stats.opposite_share)} der Paare "
                    "(Tag, verspäteter Auftrag) überwiegt an der Uhrzeit das Gegenteil.")


def gap_text(points: float) -> str:
    """Abstand in Prozentpunkten; sehr kleine Abstände als „unter 0,01“."""
    return "unter 0,01" if points < 0.01 else de(points, 2)


def verdict_stream(shifted: bool, D: int, n: int, stream_share, bound_share) -> tuple:
    """Experiment 4. `stream_share`: Anteil der gewählten Bauart; `bound_share`: Anteil mit gebundenen Ziehungen (am Auftrag)."""
    if stream_share is None:
        return "warning", NO_LATE
    if D == 0:
        if not shifted:
            return "success", (f"{n} Aufträge: {pct(stream_share, 0)}, die Nullprobe besteht. Sie allein belegt die Bindung nicht: "
                               "Ein Baustein, der nur bei D > 0 zieht, besteht sie auch. Prüfen Sie bei D > 0, ob jeder Auftrag in "
                               "beiden Welten dieselbe Ziehung hat.")
        return "error", (f"{n} Aufträge: {pct(stream_share)} „durch den Ausfall zu spät“, obwohl er nichts tut: Seed gleich, "
                         "Ziehungen verrutscht.")
    if not shifted:
        return "success", f"{n} Aufträge, D = {D}: Anteil {pct(stream_share)}. Jeder Auftrag hat in beiden Welten dieselbe Ziehung."
    if abs(stream_share - bound_share) < SAME_SHARE_TOL:
        return "warning", (f"{n} Aufträge, D = {D}: Derselbe Anteil wie mit Bindung ({pct(bound_share, 2)}), obwohl ab Auftrag "
                           f"{MODEL.outage_job} jeder Auftrag eine andere Ziehung hat. Ein gleicher Anteil belegt keine richtige "
                           "Zuordnung.")
    gap = 100 * abs(stream_share - bound_share)
    return "warning", (f"{n} Aufträge, D = {D}: Anteil {pct(stream_share, 2)}, mit Bindung {pct(bound_share, 2)} (Abstand "
                       f"{gap_text(gap)} Punkte), Netto unverändert. Ob die Zuordnung stimmt, zeigt nicht die Größe des Abstands, "
                       "sondern der Vergleich der Ziehungen je Auftrag.")


# --- Das Beispiel mit zwei Aufträgen („So funktioniert die Gegenwelt“) ------------------------------------------------------------

TWO_JOBS = A.Model(durations=(1, 3), probs=(0.5, 0.5), gap=2, deadline=3, outage_job=2)
TWO_JOBS_OUTAGE = 1


def two_job_table() -> list:
    """Die vier gleich wahrscheinlichen Dauerpaare mit der Durchlaufzeit von Auftrag 2 ohne und mit Ausfall."""
    rows = []
    for d1 in TWO_JOBS.durations:
        for d2 in TWO_JOBS.durations:
            f0 = A.schedule(TWO_JOBS, (d1, d2), 0)[1]
            f1 = A.schedule(TWO_JOBS, (d1, d2), TWO_JOBS_OUTAGE)[1]
            rows.append({"d1": d1, "d2": d2, "flow0": f0.flow, "flow1": f1.flow, "late0": f0.late, "late1": f1.late})
    return rows


def two_job_day_answers(observed=(3, 3)) -> dict:
    """Die drei Antworten „ohne Ausfall pünktlich?“ für Auftrag 2 an einem beobachteten Tag."""
    row = G.day_rows(TWO_JOBS, observed, TWO_JOBS_OUTAGE)[-1]
    return {"job": row.on_time_job, "clock": float(row.on_time_clock), "new": float(row.on_time_new)}
