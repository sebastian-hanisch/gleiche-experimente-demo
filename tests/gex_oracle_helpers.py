"""Unabhängige Rechenwege für die Tests: eigene Tagessimulation, vollständige Aufzählung, exakte Brüche.

Nichts hier ruft eine Rechenfunktion der Demo auf; aus gex_algorithm wird nur die Datenklasse Model (die Parameter) benutzt."""

import itertools
import random
from fractions import Fraction

import gex_algorithm as A

HALF = Fraction(1, 2)


def standard_exact():
    return A.Model(durations=(1, 2, 3), probs=(Fraction(3, 10), Fraction(5, 10), Fraction(2, 10)))


def random_model(rng: random.Random, max_values: int = 3):
    """Zufällige Parameter: Dauerwerte, Wahrscheinlichkeiten (als Brüche), Ankunftsabstand, Frist, Ausfall-Auftrag."""
    k = rng.randint(2, max_values)
    durations = tuple(sorted(rng.sample(range(1, 6), k)))
    weights = [rng.randint(1, 6) for _ in range(k)]
    probs = tuple(Fraction(w, sum(weights)) for w in weights)
    return A.Model(durations=durations, probs=probs, gap=rng.randint(1, 3), deadline=rng.randint(1, 6), outage_job=rng.randint(1, 3))


def finishes(model, durations, D):
    """Eigene Simulation: Ereignis für Ereignis, die Maschine merkt sich, wann sie frei ist."""
    free = 0
    out = []
    for i, d in enumerate(durations):
        ready = i * model.gap
        begin = free if free > ready else ready
        if i + 1 == model.outage_job:
            begin += D
        free = begin + d
        out.append(free)
    return out


def starts(model, durations, D):
    return [f - d for f, d in zip(finishes(model, durations, D), durations)]


def lates(model, durations, D):
    return tuple(f - i * model.gap > model.deadline for i, f in enumerate(finishes(model, durations, D)))


def weighted_days(model, n):
    for days in itertools.product(range(len(model.durations)), repeat=n):
        w = Fraction(1)
        for k in days:
            w *= Fraction(model.probs[k])
        yield w, tuple(model.durations[k] for k in days)


def brute_marginals(model, n, D):
    p = [Fraction(0)] * n
    for w, durs in weighted_days(model, n):
        for i, late in enumerate(lates(model, durs, D)):
            p[i] += w * late
    return p


def _count(n):
    return [Fraction(0)] * n, [Fraction(0)] * n


def _add(harmed, helped, w, late0, late1):
    for i, (a, b) in enumerate(zip(late0, late1)):
        if b and not a:
            harmed[i] += w
        if a and not b:
            helped[i] += w


def brute_same_job(model, n, D):
    harmed, helped = _count(n)
    for w, durs in weighted_days(model, n):
        _add(harmed, helped, w, lates(model, durs, 0), lates(model, durs, D))
    return harmed, helped


def brute_new_seed(model, n, D):
    days = list(weighted_days(model, n))
    law0, law1 = {}, {}
    for w, durs in days:
        a, b = lates(model, durs, 0), lates(model, durs, D)
        law0[a] = law0.get(a, 0) + w
        law1[b] = law1.get(b, 0) + w
    harmed, helped = _count(n)
    for a, u in law0.items():
        for b, v in law1.items():
            _add(harmed, helped, u * v, a, b)
    return harmed, helped


def shifted_durations(model, stream, shift_from):
    """Welt 1 liest ab dem Auftrag `shift_from` die jeweils nächste Zahl des Stroms."""
    n = len(stream) - 1
    return [stream[i] if i + 1 < shift_from else stream[i + 1] for i in range(n)]


def brute_shifted(model, n, D, shift_from=None):
    shift_from = model.outage_job if shift_from is None else shift_from
    harmed, helped = _count(n)
    for w, stream in weighted_days(model, n + 1):
        _add(harmed, helped, w, lates(model, stream[:n], 0), lates(model, shifted_durations(model, stream, shift_from), D))
    return harmed, helped


def lazy_clock_paths(model, n, D):
    """„An der Uhrzeit“: läuft die Zeit vorwärts und zieht eine Zahl erst, wenn eine Welt zu diesem Zeitpunkt beginnt.
    Liefert jeden vollständigen Ausgang einzeln: (Wahrscheinlichkeit, Fertigzeiten Welt 0, Fertigzeiten Welt 1)."""
    def begin(done, i, outage):
        base = max(done[-1] if done else 0, i * model.gap)
        return base + (outage if i + 1 == model.outage_job else 0)

    def walk(w, done0, done1):
        s0 = begin(done0, len(done0), 0) if len(done0) < n else None
        s1 = begin(done1, len(done1), D) if len(done1) < n else None
        if s0 is None and s1 is None:
            yield w, done0, done1
            return
        t = min(s for s in (s0, s1) if s is not None)
        for d, p in zip(model.durations, model.probs):
            new0 = done0 + (t + d,) if s0 == t else done0
            new1 = done1 + (t + d,) if s1 == t else done1
            yield from walk(w * Fraction(p), new0, new1)

    yield from walk(Fraction(1), (), ())


def lazy_clock(model, n, D):
    harmed, helped = _count(n)
    for w, done0, done1 in lazy_clock_paths(model, n, D):
        late0 = [f - i * model.gap > model.deadline for i, f in enumerate(done0)]
        late1 = [f - i * model.gap > model.deadline for i, f in enumerate(done1)]
        _add(harmed, helped, w, late0, late1)
    return harmed, helped


def slot_world(model, slots, n, D):
    """Eine Welt aus einem vollständigen Vektor je Zeitpunkt: wer zur Zeit t beginnt, bekommt slots[t]."""
    done = 0
    durs, out = [], []
    for i in range(n):
        begin = max(done, i * model.gap) + (D if i + 1 == model.outage_job else 0)
        d = slots[begin]
        durs.append(d)
        done = begin + d
        out.append(done)
    return durs, out


def full_slot_vectors(model, n, D):
    """Alle Vektoren über alle Zeitpunkte, an denen je eine Welt beginnen kann (nur für Mini-Instanzen)."""
    longest = max(model.durations)
    horizon = n * max(longest, model.gap) + D + 1
    for choice in itertools.product(range(len(model.durations)), repeat=horizon):
        w = Fraction(1)
        for k in choice:
            w *= Fraction(model.probs[k])
        yield w, tuple(model.durations[k] for k in choice)
