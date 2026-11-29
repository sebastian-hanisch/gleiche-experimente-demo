"""Kopplungen, für die beide Welten gemeinsam gerechnet werden: „verschobener Strom“ und „an der Uhrzeit“.

Eine Kopplung ist hier die gemeinsame Verteilung der beiden Welten desselben Tages bei festen Verteilungen je Welt.
Beide Funktionen geben je Auftrag harmed = P(mit Ausfall zu spät, ohne pünktlich) und helped = P(ohne zu spät, mit pünktlich)
zurück, dazu die Zahl der Zustandsübergänge. Beide Zähler werden getrennt gerechnet; ihre Differenz muss p1 - p0 sein."""

from dataclasses import dataclass

import gex_algorithm as A


@dataclass(frozen=True)
class Joint:
    harmed: tuple
    helped: tuple
    transitions: int


def shifted_stream(model: A.Model, n: int, D: int, shift_from: int | None = None) -> Joint:
    """Ein Zufallsstrom u_1, u_2, ... für beide Welten. Welt 0 gibt Auftrag i die Ziehung i. In Welt 1 zieht der
    Ausfallbaustein vor Auftrag `shift_from` eine Zahl (auch bei D = 0): ab dort bekommt Auftrag i die Ziehung i + 1.

    Zustand nach Auftrag i: (Durchlaufzeit Welt 0, Durchlaufzeit Welt 1, noch offene Ziehung für Welt 0)."""
    shift_from = model.outage_job if shift_from is None else shift_from
    pairs = list(zip(model.durations, model.probs))
    law = {(0, 0, None): 1}
    harmed, helped = [], []
    transitions = 0
    for job in range(1, n + 1):
        extra = A.outage_before(model, job, D)
        new = {}
        for (f0, f1, pending), weight in law.items():
            b0 = max(f0 - model.gap, 0)
            b1 = max(f1 - model.gap, 0) + extra
            if job < shift_from:                    # beide Welten lesen dieselbe Ziehung
                options = [(d, d, None, p) for d, p in pairs]
            elif job == shift_from:                 # Welt 0 liest u_job, der Baustein verbraucht sie in Welt 1, die u_{job+1} liest
                options = [(d0, d1, d1, p0 * p1) for d0, p0 in pairs for d1, p1 in pairs]
            else:                                   # Welt 0 liest die offene Ziehung, Welt 1 die nächste neue
                options = [(pending, d1, d1, p1) for d1, p1 in pairs]
            for d0, d1, carry, p in options:
                key = (b0 + d0, b1 + d1, carry)
                new[key] = new.get(key, 0) + weight * p
                transitions += 1
        law = new
        harmed.append(sum((w for (f0, f1, _), w in law.items() if A.is_late(model, f1) and not A.is_late(model, f0)), 0 * model.probs[0]))
        helped.append(sum((w for (f0, f1, _), w in law.items() if A.is_late(model, f0) and not A.is_late(model, f1)), 0 * model.probs[0]))
    return Joint(tuple(harmed), tuple(helped), transitions)


def _tail_factory(model: A.Model, D: int, counter: list):
    """tail(k, s, j) = P(Auftrag j zu spät | in dieser Welt beginnt Auftrag k <= j zur Zeit s, alle Ziehungen ab dort frisch)."""
    cache = {}
    pairs = list(zip(model.durations, model.probs))

    def tail(k: int, s: int, j: int):
        key = (k, s, j)
        if key in cache:
            return cache[key]
        total = 0 * model.probs[0]
        for d, p in pairs:
            counter[0] += 1
            if k == j:
                if A.is_late(model, s + d - A.arrival(model, j)):
                    total += p
            else:
                total += p * tail(k + 1, A.next_start(model, k + 1, s + d, D), j)
        cache[key] = total
        return total

    return tail


def clock(model: A.Model, n: int, D: int) -> Joint:
    """„An der Uhrzeit“: eine unabhängige Zahl je Zeitpunkt t; wer in einer der beiden Welten zur Zeit t beginnt, bekommt sie.

    Die Zustände (nächster Auftrag und seine Startzeit je Welt) werden in der Reihenfolge der Zeit abgearbeitet, jeder
    Zeitpunkt wird dabei genau einmal gezogen. Beginnt in einem Schritt eine Welt als erste den Auftrag j, steht ihr Ausgang fest;
    die andere Welt beginnt ihre noch fehlenden Aufträge erst später, also mit Ziehungen, die noch niemand gelesen hat.
    Ihre bedingte Verspätungswahrscheinlichkeit ist deshalb die einer Welt allein (tail)."""
    zero = 0 * model.probs[0]
    harmed = [zero] * n
    helped = [zero] * n
    counter = [0]
    tail0 = _tail_factory(model, 0, counter)
    tail1 = _tail_factory(model, D, counter)
    done_time = None                                                    # Startzeit einer Welt, die keinen Auftrag mehr hat
    pairs = list(zip(model.durations, model.probs))
    start = (1, A.next_start(model, 1, 0, 0), 1, A.next_start(model, 1, 0, D))
    buckets = {min(start[1], start[3]): {start: 1}}
    while buckets:
        t = min(buckets)
        for (k0, s0, k1, s1), weight in buckets.pop(t).items():
            move0 = s0 == t
            move1 = s1 == t
            for d, p in pairs:
                counter[0] += 1
                w = weight * p
                n0, t0, n1, t1 = k0, s0, k1, s1
                late0 = late1 = False
                if move0:
                    late0 = A.is_late(model, t + d - A.arrival(model, k0))
                    n0 = k0 + 1
                    t0 = A.next_start(model, n0, t + d, 0) if n0 <= n else done_time
                if move1:
                    late1 = A.is_late(model, t + d - A.arrival(model, k1))
                    n1 = k1 + 1
                    t1 = A.next_start(model, n1, t + d, D) if n1 <= n else done_time
                if move0 and move1 and k0 == k1:                        # beide beginnen denselben Auftrag zur selben Zeit
                    if late1 and not late0:
                        harmed[k0 - 1] += w
                    if late0 and not late1:
                        helped[k0 - 1] += w
                else:
                    if move0 and n1 <= k0:                              # Welt 0 beginnt Auftrag k0 als erste
                        q = tail1(n1, t1, k0)
                        if late0:
                            helped[k0 - 1] += w * (1 - q)
                        else:
                            harmed[k0 - 1] += w * q
                    if move1 and n0 <= k1:                              # Welt 1 beginnt Auftrag k1 als erste
                        q = tail0(n0, t0, k1)
                        if late1:
                            harmed[k1 - 1] += w * (1 - q)
                        else:
                            helped[k1 - 1] += w * q
                if t0 is done_time and t1 is done_time:
                    continue
                key = (n0, t0, n1, t1)
                nxt = min(x for x in (t0, t1) if x is not done_time)
                bucket = buckets.setdefault(nxt, {})
                bucket[key] = bucket.get(key, 0) + w
    return Joint(tuple(harmed), tuple(helped), counter[0])
