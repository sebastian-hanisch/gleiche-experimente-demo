"""Kern der Demo (nur Standardbibliothek): eine Maschine, Reihenfolge nach Ankunft, leerer Start, zwei Welten desselben Tages.

Welt 0 läuft ohne, Welt 1 mit Ausfall: D Zeiteinheiten Stillstand unmittelbar bevor der Ausfall-Auftrag beginnen kann.
Auftrag i (ab 1) kommt zur Zeit gap*(i-1) an und ist zu spät, wenn seine Durchlaufzeit (Fertigstellung minus Ankunft) über der Frist liegt.

Hier steht alles, was nur die Verteilung **je Welt** braucht: die Spätwahrscheinlichkeiten je Auftrag (Rekursion über die
Durchlaufzeit), die Schranken über alle Kopplungen und die zwei Randformeln („am Auftrag“, „neuer Seed“).
Die Rechnungen, die beide Welten gemeinsam brauchen, stehen in gex_couplings.py. Alle Rechenfunktionen funktionieren mit
float und mit fractions.Fraction (die Wahrscheinlichkeiten im Modell bestimmen den Zahlentyp)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    durations: tuple = (1, 2, 3)      # mögliche Bearbeitungsdauern in Zeiteinheiten
    probs: tuple = (0.3, 0.5, 0.2)    # ihre Wahrscheinlichkeiten
    gap: int = 2                      # Ankunftsabstand
    deadline: int = 3                 # Frist für die Durchlaufzeit
    outage_job: int = 3               # unmittelbar bevor dieser Auftrag beginnen kann, steht die Maschine D Zeiteinheiten


STANDARD = Model()


@dataclass(frozen=True)
class Step:
    job: int          # Auftragsnummer ab 1
    arrival: int
    start: int
    duration: int
    finish: int
    flow: int         # Durchlaufzeit
    late: bool


def arrival(model: Model, job: int) -> int:
    return model.gap * (job - 1)


def outage_before(model: Model, job: int, D: int) -> int:
    """Stillstand, der unmittelbar vor Beginn dieses Auftrags liegt."""
    return D if job == model.outage_job else 0


def next_start(model: Model, job: int, done: int, D: int) -> int:
    """Start von Auftrag `job`, wenn der Vorgänger zur Zeit `done` fertig ist (für Auftrag 1: done = 0)."""
    return max(done, arrival(model, job)) + outage_before(model, job, D)


def is_late(model: Model, flow: int) -> bool:
    """Durchlaufzeit genau gleich der Frist ist pünktlich."""
    return flow > model.deadline


def schedule(model: Model, durations, D: int) -> list:
    """Ein Tag mit festen Dauern je Auftrag: Liste von Step in Auftragsreihenfolge."""
    done = 0
    steps = []
    for job, d in enumerate(durations, start=1):
        start = next_start(model, job, done, D)
        done = start + d
        flow = done - arrival(model, job)
        steps.append(Step(job, arrival(model, job), start, d, done, flow, is_late(model, flow)))
    return steps


def late_probs(model: Model, n: int, D: int) -> list:
    """p_j = P(Auftrag j zu spät) in einer Welt allein, j = 1..n.

    Rekursion über die Durchlaufzeit F: F_j = max(F_{j-1} - gap, 0) + Stillstand + Dauer, F_0 = 0."""
    law = {0: 1}
    out = []
    for job in range(1, n + 1):
        new = {}
        extra = outage_before(model, job, D)
        for flow, weight in law.items():
            base = max(flow - model.gap, 0) + extra
            for d, p in zip(model.durations, model.probs):
                key = base + d
                new[key] = new.get(key, 0) + weight * p
        law = new
        out.append(sum((w for f, w in law.items() if is_late(model, f)), 0 * model.probs[0]))
    return out


def count_marginal_transitions(model: Model, n: int, D: int) -> int:
    """Zahl der Zustandsübergänge (Zustand mal Dauerwert) von late_probs, zum Nennen des Rechenaufwands."""
    states = {0}
    total = 0
    for job in range(1, n + 1):
        total += len(states) * len(model.durations)
        states = {max(f - model.gap, 0) + outage_before(model, job, D) + d for f in states for d in model.durations}
    return total


# --- Zielgrößen ------------------------------------------------------------------------------------------------------------------

def share(harmed, p1, n: int | None = None):
    """Anteil „durch den Ausfall“: Summe harmed / Summe p1 über die Aufträge 1..n; None, wenn mit Ausfall keiner zu spät sein kann."""
    n = len(p1) if n is None else n
    den = sum(p1[:n])
    if den <= 0:
        return None
    return sum(harmed[:n]) / den


def netto(p0, p1) -> list:
    """harmed - helped je Auftrag; in jeder Kopplung gleich p1 - p0."""
    return [b - a for a, b in zip(p0, p1)]


def harmed_job(p0, p1) -> list:
    """„Am Auftrag“: harmed je Auftrag = p1 - p0. Gilt, weil in diesem Modell mit Ausfall nie ein Auftrag früher fertig ist."""
    return [b - a for a, b in zip(p0, p1)]


def harmed_new(p0, p1) -> list:
    """„Neuer Seed“: Welt 0 und Welt 1 sind unabhängig, harmed je Auftrag = p1 * (1 - p0)."""
    return [b * (1 - a) for a, b in zip(p0, p1)]


def bounds_per_job(p0, p1) -> tuple:
    """Kleinstes und größtes harmed je Auftrag, das eine Kopplung mit diesen Verteilungen je Welt haben kann."""
    lo = [max(b - a, 0 * b) for a, b in zip(p0, p1)]
    hi = [min(b, 1 - a) for a, b in zip(p0, p1)]
    return lo, hi


def share_bounds(p0, p1, n: int | None = None) -> tuple:
    """Schranken für den Anteil, aus den Schranken je Auftrag summiert (die obere ist je Auftrag gebildet)."""
    lo, hi = bounds_per_job(p0, p1)
    return share(lo, p1, n), share(hi, p1, n)
