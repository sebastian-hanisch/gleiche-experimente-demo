"""Gegenprobe mit gelockerter Struktur: Welche Aussagen hängen an „eine Maschine, Reihenfolge nach Ankunft“?

Kein Teil der App. Gerechnet wird durch vollständiges Aufzählen aller 3^n Tage mit ganzzahligen Gewichten (Dauer 1/2/3 mit
3/5/2 Zehnteln), also exakt. „Am Auftrag“ heißt hier wie auf der Seite: derselbe Auftrag hat in beiden Welten dieselbe Dauer.

Strukturen (Ausfall: eine Maschine steht D Zeiteinheiten, beschrieben je Struktur):
  fifo1    eine Maschine, Reihenfolge nach Ankunft, Ausfall unmittelbar bevor Auftrag 3 beginnen kann (das Modell der Seite)
  fifo2    zwei gleiche Maschinen, gemeinsame Schlange nach Ankunft; die Maschine, die Auftrag 3 nimmt, steht davor
  fifo3    drei gleiche Maschinen, sonst wie fifo2
  jsq2     zwei Maschinen mit eigener Schlange; ein Auftrag geht zur Maschine mit weniger Aufträgen (Gleichstand: Maschine 1);
           die Maschine, die Auftrag 3 bekommt, steht unmittelbar bevor sie ihn beginnt
  spt      eine Maschine, kürzeste Dauer zuerst (ohne Unterbrechung); die Maschine steht unmittelbar vor ihrem dritten Start,
           danach wählt die Regel unter allen dann Wartenden
  lcfs     eine Maschine, zuletzt angekommener Auftrag zuerst, Ausfall wie bei spt

Ausführen:  python tools/gex_strukturprobe.py            (Tabelle für n = 8, D = 0..4)
            python tools/gex_strukturprobe.py --n 6
"""

import argparse
import itertools
from fractions import Fraction

DURATIONS = (1, 2, 3)
WEIGHTS = (3, 5, 2)          # in Zehnteln
DEADLINE = 3
OUTAGE_JOB = 3


def finish_fifo(durations, D, machines, gap):
    """Gleiche Maschinen, eine Schlange nach Ankunft (Kiefer-Wolfowitz): der nächste Auftrag nimmt die zuerst freie Maschine."""
    free = [0] * machines
    out = []
    for i, d in enumerate(durations):
        m = min(range(machines), key=lambda j: (free[j], j))
        start = max(free[m], gap * i) + (D if i + 1 == OUTAGE_JOB else 0)
        free[m] = start + d
        out.append(free[m])
    return out


def finish_jsq(durations, D, machines, gap):
    """Eigene Schlange je Maschine; Zuweisung bei Ankunft an die Maschine mit den wenigsten noch nicht fertigen Aufträgen."""
    queues = [[] for _ in range(machines)]      # Fertigstellungszeiten je Maschine, aufsteigend
    out = []
    for i, d in enumerate(durations):
        t = gap * i
        m = min(range(machines), key=lambda j: (sum(f > t for f in queues[j]), j))
        previous = queues[m][-1] if queues[m] else 0
        start = max(previous, t) + (D if i + 1 == OUTAGE_JOB else 0)
        queues[m].append(start + d)
        out.append(start + d)
    return out


def finish_priority(durations, D, rule, gap):
    """Eine Maschine, ohne Unterbrechung; `rule` wählt unter den wartenden Aufträgen. Ausfall vor dem dritten Start."""
    n = len(durations)
    waiting, done = [], [None] * n
    t, arrived, starts = 0, 0, 0
    while starts < n:
        while arrived < n and gap * arrived <= t:
            waiting.append(arrived)
            arrived += 1
        if not waiting:
            t = gap * arrived
            continue
        if starts + 1 == OUTAGE_JOB and D:
            t += D                              # Stillstand unmittelbar vor dem dritten Start
            while arrived < n and gap * arrived <= t:
                waiting.append(arrived)
                arrived += 1
        if rule == "spt":
            job = min(waiting, key=lambda j: (durations[j], j))
        elif rule == "lcfs":
            job = max(waiting)
        else:
            job = min(waiting)
        waiting.remove(job)
        t += durations[job]
        done[job] = t
        starts += 1
    return done


STRUCTURES = {
    "fifo1": ("eine Maschine, nach Ankunft (Modell der Seite)", lambda ds, D, gap: finish_fifo(ds, D, 1, gap), 2),
    "fifo2": ("zwei Maschinen, gemeinsame Schlange", lambda ds, D, gap: finish_fifo(ds, D, 2, gap), 1),
    "fifo3": ("drei Maschinen, gemeinsame Schlange", lambda ds, D, gap: finish_fifo(ds, D, 3, gap), 1),
    "jsq2": ("zwei Maschinen, kürzeste Schlange", lambda ds, D, gap: finish_jsq(ds, D, 2, gap), 1),
    "spt": ("eine Maschine, kürzeste Dauer zuerst", lambda ds, D, gap: finish_priority(ds, D, "spt", gap), 2),
    "lcfs": ("eine Maschine, letzte Ankunft zuerst", lambda ds, D, gap: finish_priority(ds, D, "lcfs", gap), 2),
}


def enumerate_structure(name, n, D, gap=None):
    """Exakte Kennzahlen: p0, p1, harmed, helped je Auftrag (am Auftrag), Verteilungen der Verspätungsmuster je Welt."""
    _, finish, default_gap = STRUCTURES[name]
    gap = default_gap if gap is None else gap
    p0, p1, harmed, helped = [0] * n, [0] * n, [0] * n, [0] * n
    law0, law1 = {}, {}
    earlier = 0                                  # (Tag, Auftrag), die mit Ausfall früher fertig sind
    for durations in itertools.product(DURATIONS, repeat=n):
        w = 1
        for d in durations:
            w *= WEIGHTS[DURATIONS.index(d)]
        f0, f1 = finish(durations, 0, gap), finish(durations, D, gap)
        late0 = tuple(f0[i] - gap * i > DEADLINE for i in range(n))
        late1 = tuple(f1[i] - gap * i > DEADLINE for i in range(n))
        law0[late0] = law0.get(late0, 0) + w
        law1[late1] = law1.get(late1, 0) + w
        for i in range(n):
            earlier += f1[i] < f0[i]
            p0[i] += w * late0[i]
            p1[i] += w * late1[i]
            harmed[i] += w * (late1[i] and not late0[i])
            helped[i] += w * (late0[i] and not late1[i])
    den = 10 ** n
    frac = lambda xs: [Fraction(x, den) for x in xs]
    return {
        "gap": gap, "p0": frac(p0), "p1": frac(p1), "harmed": frac(harmed), "helped": frac(helped), "earlier_pairs": earlier,
        "law0": {k: Fraction(v, den) for k, v in law0.items()}, "law1": {k: Fraction(v, den) for k, v in law1.items()},
    }


def shares(result):
    """Anteil am Auftrag, untere Schranke je Auftrag, neuer Seed (alle als Bruch); None, wenn nie jemand zu spät ist."""
    p0, p1 = result["p0"], result["p1"]
    total = sum(p1)
    if total == 0:
        return None
    job = sum(result["harmed"]) / total
    low = sum(max(Fraction(0), b - a) for a, b in zip(p0, p1)) / total
    new = sum(b * (1 - a) for a, b in zip(p0, p1)) / total
    return {"job": job, "low": low, "new": new, "helped": sum(result["helped"]), "jobs_better": sum(b < a for a, b in zip(p0, p1))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--n", type=int, default=8)
    args = parser.parse_args()
    print(f"n = {args.n}, Frist {DEADLINE}; Anteil an den mit Ausfall verspäteten Aufträgen in %")
    print(f"{'Struktur':8s} {'Abstand':>7s} {'D':>2s} {'am Auftrag':>11s} {'untere Schr.':>12s} {'neuer Seed':>11s} {'helped je Tag':>14s} "
          f"{'früher fertig':>14s} {'p1<p0':>6s}")
    for name in STRUCTURES:
        for D in range(5):
            r = enumerate_structure(name, args.n, D)
            s = shares(r)
            if s is None:
                print(f"{name:8s} {r['gap']:7d} {D:2d}  niemand zu spät")
                continue
            print(f"{name:8s} {r['gap']:7d} {D:2d} {100 * float(s['job']):11.2f} {100 * float(s['low']):12.2f} {100 * float(s['new']):11.2f} "
                  f"{float(s['helped']):14.5f} {r['earlier_pairs']:14d} {s['jobs_better']:6d}")


if __name__ == "__main__":
    main()
