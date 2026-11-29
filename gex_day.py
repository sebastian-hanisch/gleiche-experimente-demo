"""Ein einzelner Tag: der gezeigte Tag (aus dem Zufalls-Seed) und die Rechnung am Einzeltag.

Beobachtet ist immer der Tag **mit** Ausfall (Welt 1). Gefragt ist je verspätetem Auftrag: Wäre er ohne Ausfall pünktlich gewesen?
  am Auftrag    jeder Auftrag behält seine Dauer: Antwort ja oder nein
  an der Uhrzeit  die Dauer hängt am Startzeitpunkt: beobachtete Zeitpunkte behalten ihren Wert, nie benutzte sind unbekannt
  neuer Seed    die Welt ohne Ausfall wird neu gezogen: Antwort 1 - p0 dieses Auftrags, an jedem Tag gleich
Die Antwort „an der Uhrzeit“ wird als exakter Bruch gerechnet (ganzzahlige Gewichte), damit „genau halb“ und „0 oder 1“
keine Rundungsfrage sind."""

import itertools
import math
from dataclasses import dataclass
from fractions import Fraction

import gex_algorithm as A
import gex_rng

SPARE_SALT = 0x5EED_0F_5107          # zweiter Strom für die (nur zur Anschauung gezeigten) Werte nie benutzter Zeitpunkte


def draw_stream(model: A.Model, seed: int, count: int) -> tuple:
    """Die ersten `count` Ziehungen des Zufallsstroms zum Zufalls-Seed; eine längere Schicht verlängert den Tag nur."""
    rng = gex_rng.SplitMix64(seed)
    probs = [float(p) for p in model.probs]
    return tuple(model.durations[rng.choice(probs)] for _ in range(count))


def observed_day(model: A.Model, seed: int, n: int) -> tuple:
    """Dauern je Auftrag des gezeigten Tages (Welt 1, mit Ausfall)."""
    return draw_stream(model, seed, n)


def spare_values(model: A.Model, seed: int, count: int) -> tuple:
    """Eine mögliche Ausprägung je Zeitpunkt 0..count-1; nur für die schraffierten Balken, in keiner Wahrscheinlichkeit verwendet."""
    return draw_stream(model, seed ^ SPARE_SALT, count)


@dataclass(frozen=True)
class ClockStep:
    step: A.Step
    observed: bool      # Zeitpunkt wurde auch in der beobachteten Welt benutzt: Dauer bekannt


def clock_example(model: A.Model, observed, D: int, seed: int) -> list:
    """Eine mögliche Welt ohne Ausfall „an der Uhrzeit“ (für die Zeitleiste); nie benutzte Zeitpunkte bekommen einen Beispielwert."""
    slots = {s.start: s.duration for s in A.schedule(model, observed, D)}
    n = len(observed)
    longest = max(model.durations)
    spare = spare_values(model, seed, n * max(longest, model.gap) + D + longest + 1)
    done = 0
    out = []
    for job in range(1, n + 1):
        start = A.next_start(model, job, done, 0)
        seen = start in slots
        d = slots[start] if seen else spare[start]
        done = start + d
        flow = done - A.arrival(model, job)
        out.append(ClockStep(A.Step(job, A.arrival(model, job), start, d, done, flow, A.is_late(model, flow)), seen))
    return out


def integer_weights(model: A.Model) -> tuple:
    """Die Wahrscheinlichkeiten als ganze Zahlen über einem gemeinsamen Nenner."""
    fracs = [Fraction(p).limit_denominator(10_000) for p in model.probs]
    den = math.lcm(*(f.denominator for f in fracs))
    return tuple(int(f * den) for f in fracs), den


def clock_answers(model: A.Model, observed, D: int) -> list:
    """Je Auftrag q_j = P(ohne Ausfall pünktlich | beobachteter Tag mit Ausfall), „an der Uhrzeit“, als Fraction.

    Rekursion über die Fertigstellungszeit in Welt 0: Beginnt sie zu einem beobachteten Zeitpunkt, ist die Dauer bekannt, sonst
    hat der Zeitpunkt seine ursprüngliche Verteilung (sein Wert beeinflusst nicht, welche Zeitpunkte in Welt 1 benutzt wurden)."""
    slots = {s.start: s.duration for s in A.schedule(model, observed, D)}
    weights, den = integer_weights(model)
    law = {0: 1}
    total = 1
    out = []
    for job in range(1, len(observed) + 1):
        new = {}
        for done, w in law.items():
            start = A.next_start(model, job, done, 0)
            if start in slots:
                key = start + slots[start]
                new[key] = new.get(key, 0) + w * den
            else:
                for d, q in zip(model.durations, weights):
                    new[start + d] = new.get(start + d, 0) + w * q
        law = new
        total *= den
        on_time = sum(w for done, w in law.items() if not A.is_late(model, done - A.arrival(model, job)))
        out.append(Fraction(on_time, total))
    return out


CATEGORIES = ("gleich", "offen", "halb", "gegenteil")
CATEGORY_TEXT = {
    "gleich": "gleich",
    "offen": "Uhrzeit offen, gleiche Seite",
    "halb": "genau halb",
    "gegenteil": "das Gegenteil überwiegt",
}


def category(a: int, q: Fraction) -> str:
    """Vergleich der 0/1-Antwort am Auftrag mit der Wahrscheinlichkeit an der Uhrzeit."""
    gap = abs(q - a)
    if gap == 0:
        return "gleich"
    if gap < Fraction(1, 2):
        return "offen"
    if gap == Fraction(1, 2):
        return "halb"
    return "gegenteil"


@dataclass(frozen=True)
class DayRow:
    job: int
    flow_observed: int
    flow_job: int            # Durchlaufzeit ohne Ausfall, wenn der Auftrag seine Dauer behält
    on_time_job: int         # 1: am Auftrag wäre er ohne Ausfall pünktlich
    on_time_clock: Fraction
    on_time_new: float
    category: str


def day_rows(model: A.Model, observed, D: int, p0=None) -> list:
    """Eine Zeile je mit Ausfall verspätetem Auftrag des beobachteten Tages."""
    n = len(observed)
    p0 = A.late_probs(model, n, 0) if p0 is None else p0
    with_outage = A.schedule(model, observed, D)
    without = A.schedule(model, observed, 0)
    q = clock_answers(model, observed, D)
    rows = []
    for i in range(n):
        if not with_outage[i].late:
            continue
        a = int(not without[i].late)
        rows.append(DayRow(i + 1, with_outage[i].flow, without[i].flow, a, q[i], 1 - p0[i], category(a, q[i])))
    return rows


# --- alle Tage ---------------------------------------------------------------------------------------------------------------------

HIST_LABELS = ("genau 0", "0 bis 10", "10 bis 20", "20 bis 30", "30 bis 40", "40 bis unter 50", "genau 50", "über 50 bis 60",
               "60 bis 70", "70 bis 80", "80 bis 90", "90 bis 100", "genau 100")


def hist_bin(q: Fraction) -> int:
    """Klasse einer Antwort q; 0, 1/2 und 1 haben eigene Klassen, die übrigen sind Zehnerschritte (obere Grenze eingeschlossen)."""
    if q == 0:
        return 0
    if q == 1:
        return 12
    if q == Fraction(1, 2):
        return 6
    tenth = math.ceil(q * 10)                         # 1..10
    return tenth if tenth <= 5 else tenth + 1


@dataclass(frozen=True)
class AllDays:
    n: int
    D: int
    days: int
    late_pairs: float           # erwartete Zahl verspäteter Aufträge je Tag (Gewicht aller Paare)
    share_job: float | None     # gewichtetes Mittel der Einzeltagantworten am Auftrag
    share_clock: float | None   # dasselbe an der Uhrzeit
    open_share: float | None    # Anteil der Paare mit 0 < q < 1
    far_share: float | None     # Anteil der Paare mit Abstand über 0,1
    opposite_share: float | None  # Anteil der Paare, bei denen an der Uhrzeit das Gegenteil überwiegt (Abstand über 0,5)
    days_late: float            # Wahrscheinlichkeit eines Tages mit mindestens einem verspäteten Auftrag
    days_opposite: float | None  # Anteil dieser Tage mit mindestens einem Auftrag „Gegenteil überwiegt“
    hist: tuple                 # (Anteile der Paare je Klasse, wenn am Auftrag „nein“; dito, wenn „ja“)


def all_days(model: A.Model, n: int, D: int) -> AllDays:
    """Zählt alle len(durations)**n Tage auf und gewichtet jeden mit seiner Wahrscheinlichkeit."""
    probs = {d: float(p) for d, p in zip(model.durations, model.probs)}
    p0 = A.late_probs(model, n, 0)
    pairs = sum_a = sum_q = n_open = n_far = n_opp = 0.0
    days_late = days_opp = 0.0
    hist = [[0.0] * len(HIST_LABELS), [0.0] * len(HIST_LABELS)]
    count = 0
    for durations in itertools.product(model.durations, repeat=n):
        count += 1
        w = 1.0
        for d in durations:
            w *= probs[d]
        rows = day_rows(model, durations, D, p0)
        if not rows:
            continue
        days_late += w
        opposite_here = False
        for r in rows:
            q = r.on_time_clock
            pairs += w
            sum_a += w * r.on_time_job
            sum_q += w * float(q)
            n_open += w * (0 < q < 1)
            n_far += w * (abs(q - r.on_time_job) > Fraction(1, 10))
            if r.category == "gegenteil":
                n_opp += w
                opposite_here = True
            hist[r.on_time_job][hist_bin(q)] += w
        days_opp += w * opposite_here
    if pairs <= 0:
        empty = tuple(tuple(0.0 for _ in HIST_LABELS) for _ in range(2))
        return AllDays(n, D, count, 0.0, None, None, None, None, None, days_late, None, empty)
    return AllDays(
        n, D, count, pairs, sum_a / pairs, sum_q / pairs, n_open / pairs, n_far / pairs, n_opp / pairs, days_late,
        days_opp / days_late, tuple(tuple(x / pairs for x in row) for row in hist),
    )


# --- Experiment 4: welche Ziehung bekommt welcher Auftrag -------------------------------------------------------------------------

@dataclass(frozen=True)
class DrawRow:
    job: int
    draw0: int          # Nummer der Ziehung im Strom, ohne Ausfall
    value0: int
    draw1: int          # dito, mit Ausfall
    value1: int
    late0: bool
    late1: bool


def draw_table(model: A.Model, seed: int, n: int, D: int, shifted: bool) -> list:
    """Beide Welten eines Tages aus einem Strom. Gebunden: Auftrag i liest in beiden Welten die Ziehung i. Verschoben: In der
    Welt mit Ausfallbaustein verbraucht dieser vor dem Ausfall-Auftrag eine Ziehung, danach rückt jeder Auftrag um eine weiter."""
    stream = draw_stream(model, seed, n + 1)
    index0 = list(range(1, n + 1))
    index1 = [i + 1 if shifted and i >= model.outage_job else i for i in index0]
    world0 = A.schedule(model, [stream[i - 1] for i in index0], 0)
    world1 = A.schedule(model, [stream[i - 1] for i in index1], D)
    return [DrawRow(j + 1, index0[j], stream[index0[j] - 1], index1[j], stream[index1[j] - 1], world0[j].late, world1[j].late)
            for j in range(n)]
