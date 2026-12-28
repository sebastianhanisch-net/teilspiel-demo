"""Teilspiele in Leduc während der Partie neu rechnen: naiv (nur den Rest als eigenes Spiel) und sicher (Re-solving-Gadget).

Ein Teilspiel ist ein öffentlicher Zustand nach der ersten Setzrunde: der Verlauf der Runde 1 und die öffentliche Karte (5 Verläufe × 3 Ränge = 15 Teilspiele).
Jede Seite wird für sich neu gerechnet (30 Rechnungen je Verfahren), dann werden beide neuen Teile in die Ausgangsstrategie eingesetzt.

* naiv: beide Kartenverteilungen aus der Ausgangsstrategie (Zufall mal Reichweite beider Spieler) und das Teilspiel als eigenes Spiel lösen.
* sicher (Re-solving; Burch, Johanson, Bowling 2014; Brown, Sandholm 2017, S. 5): Gewichte nur aus Zufall und eigener Reichweite; davor steht für jede Karte des
  Gegners die Wahl, das Teilspiel zu betreten oder den Wert zu nehmen, den seine beste Antwort gegen die Ausgangsstrategie dort erreicht hätte.

Kern und Baum sind die wörtlichen Kopien der Wurzeldemo (tls_games, tls_tree, tls_strategy, tls_cfr, tls_seqform)."""

from fractions import Fraction as Fr

import tls_cfr as CF
import tls_games as G
import tls_rng as R
import tls_seqform as Q
import tls_strategy as S
from tls_tree import build

LEDUC = G.Leduc()
MIN_WEIGHT = Fr(1, 10 ** 12)         # Teilspiele, in die niemand mit mehr Gewicht kommt, bleiben wie in der Ausgangsstrategie


def end_states(spiel=LEDUC) -> list:
    """Alle Endzustände des vollen Spiels in fester Reihenfolge (Tiefensuche)."""
    out = []

    def rec(s):
        k = spiel.kind(s)
        if k == "t":
            out.append(s)
        elif k == "c":
            for _, _, child in spiel.chance(s):
                rec(child)
        else:
            for a in spiel.actions(s):
                rec(spiel.child(s, a))

    rec(spiel.root())
    return out


class Gestoert(G.Leduc):
    """Leduc mit um höchstens `eps` geänderten Auszahlungen (für die Rundungsprobe). Jeder Endzustand bekommt eine eigene Störung: die Zahl mit seiner Nummer aus dem
    SplitMix64-Strom zum Zufalls-Seed. Sie hängt nur am Zustand, ist also im vollen Spiel und im Teilspiel dieselbe."""

    def __init__(self, eps: float, seed: int):
        self.eps, self.seed = Fr(eps), seed
        states = end_states(G.Leduc())
        self._u = dict(zip(states, R.uniform_block(seed, len(states)).tolist()))

    def payoff0(self, s):
        return super().payoff0(s) + self.eps * (2 * Fr(self._u[s]) - 1)


def round1_states(spiel=LEDUC) -> dict:
    """Verläufe von Runde 1, nach denen Runde 2 kommt, mit den Einsätzen: {Verlauf: (Einsatz 0, Einsatz 1)}."""
    out = {}

    def rec(s):
        h = s[3]
        if h.endswith("f"):
            return
        if spiel._round_over(h):
            out[h] = (s[4], s[5])
            return
        for a in spiel.actions(s):
            rec(spiel.child(s, a))

    rec(((0, 1), None, 1, "", 1, 1, ""))
    return out


def public_deals(spiel=LEDUC) -> list:
    """[(private Karten, öffentliche Karte, Wahrscheinlichkeit)] aller Kartenfolgen (Runde 1 ohne Einsätze betrachtet)."""
    out = []
    for c0, p0, s0 in spiel.chance(spiel.root()):
        for c1, p1, s1 in spiel.chance(s0):
            probe = ((c0, c1), None, 1, "cc", 1, 1, "")
            for c, pc, _ in spiel.chance(probe):
                out.append(((c0, c1), c, p0 * p1 * pc))
    return out


def reach_round1(T, st, p: int, card: int, h1: str) -> float:
    """Produkt der eigenen Wahrscheinlichkeiten von Spieler p (Karte `card`) entlang des Verlaufs `h1` der Runde 1 nach der Strategie `st`."""
    r = 1.0
    for k, a in enumerate(h1):
        if k % 2 != p:
            continue
        i = T.ikeys[p][(p, card, None, "", h1[:k])]
        r *= st[p][i][T.iacts[p][i].index(a)]
    return r


class Teilspiel:
    """Ein Teilspiel als eigenes Spiel: Zufall über die privaten Karten mit den vorgegebenen Gewichten, danach Runde 2 von Leduc.

    `gadget` = None (naiv) oder (q, {Karte: Wert für q}): vorher wählt Spieler q „t“ (den Wert nehmen) oder „f“ (ins Teilspiel).
    Informationsschlüssel wie im vollen Spiel, damit sich die Strategie zurücksetzen lässt."""

    def __init__(self, h1: str, pub: int, bets: tuple, weights: dict, gadget=None, spiel=LEDUC):
        self.h1, self.pub, self.bets, self.gadget, self.spiel = h1, pub, bets, gadget, spiel
        total = sum(weights.values())
        self.w = {k: v / total for k, v in weights.items() if v > 0}

    def root(self):
        return ("R",)

    def kind(self, s):
        if s[0] == "R":
            return "c"
        if s[0] == "G":
            return "p"
        if s[0] == "T":
            return "t"
        return self.spiel.kind(s[1])

    def chance(self, s):
        out = []
        for priv, w in self.w.items():
            base = (priv, self.pub, 2, "", self.bets[0], self.bets[1], self.h1)
            out.append((priv, w, ("G", priv, base) if self.gadget else ("L", base)))
        return out

    def player(self, s):
        return self.gadget[0] if s[0] == "G" else self.spiel.player(s[1])

    def actions(self, s):
        return ("t", "f") if s[0] == "G" else self.spiel.actions(s[1])

    def child(self, s, a):
        if s[0] == "G":
            return ("T", s[1]) if a == "t" else ("L", s[2])
        return ("L", self.spiel.child(s[1], a))

    def infokey(self, s, p):
        if s[0] == "G":
            return (p, "gadget", s[1][p])
        return self.spiel.infokey(s[1], p)

    def payoff0(self, s):
        if s[0] == "T":
            q, values = self.gadget
            v = values[s[1][q]]
            return v if q == 0 else -v
        return self.spiel.payoff0(s[1])


def blueprint_on(T_full, st_full, T_sub):
    """Die Ausgangsstrategie auf den Teilbaum übertragen (gleiche Informationsschlüssel); am Gadget-Knoten gleichverteilt (wird ersetzt)."""
    out = []
    for p in (0, 1):
        rows = []
        for key in T_sub.ilist[p]:
            if key[1] == "gadget":
                rows.append([0.5, 0.5])
            else:
                rows.append(list(st_full[p][T_full.ikeys[p][key]]))
        out.append(rows)
    return out


def opponent_values(T_full, st_full, sub: Teilspiel, q: int) -> dict:
    """Wert der besten Antwort von Spieler q gegen die Strategie `st_full` im Teilspiel, je eigener Karte von q (Gewichte wie im Teilspiel, ohne Gadget)."""
    T = build(sub)
    st = blueprint_on(T_full, st_full, T)
    _, choice = S.best_response(T, st, q)
    st[q] = [[1.0 if a == c else 0.0 for a in range(T.nact[q][i])] for i, c in enumerate(choice)]
    val = [0.0] * T.n
    for h in range(T.n - 1, -1, -1):
        k = T.kind[h]
        if k == "t":
            val[h] = T.payf[h] * (1 if q == 0 else -1)
        elif k == "c":
            val[h] = sum(pr * val[c] for pr, c in zip(T.probf[h], T.kids[h]))
        else:
            s = st[T.player[h]][T.info[h]]
            val[h] = sum(s[a] * val[c] for a, c in enumerate(T.kids[h]))
    num, den = {}, {}
    for priv, pr, child in zip(T.acts[0], T.probf[0], T.kids[0]):
        num[priv[q]] = num.get(priv[q], 0.0) + pr * val[child]
        den[priv[q]] = den.get(priv[q], 0.0) + pr
    return {c: num[c] / den[c] for c in num}


def loese_teil(T, p: int, loeser: str, schritte: int):
    """Die Verhaltensstrategie von Spieler p in einem (kleinen) Teilbaum: CFR⁺ (Durchschnitt nach `schritte` Schritten) oder das Sequenzform-LP."""
    if loeser == "lp":
        sf = Q.SeqForm(T)
        _, x = Q.solve_lp(sf, p)
        return Q.realization_to_behavior(sf, x, p)
    solver = CF.CFRSolver(T, "cfrplus")
    for _ in range(schritte):
        solver.step()
    return solver.average()[p]


def teilspiele(T_full, ausgang, verfahren: str, spiel=LEDUC):
    """Alle Teilspiele, in denen neu gerechnet wird: (p, q, h1, pub, Teilspiel). `verfahren`: „naiv“ oder „sicher“."""
    if verfahren not in ("naiv", "sicher"):
        raise ValueError(verfahren)
    deals = public_deals(spiel)
    for h1, bets in round1_states(spiel).items():
        for pub in (0, 1, 2):
            for p in (0, 1):
                q = 1 - p
                wp, wq = {}, {}
                for priv, c, pr in deals:
                    if c != pub:
                        continue
                    rp = reach_round1(T_full, ausgang, p, priv[p], h1)
                    rq = reach_round1(T_full, ausgang, q, priv[q], h1)
                    wp[priv] = pr * Fr(rp)
                    wq[priv] = pr * Fr(rp) * Fr(rq)
                if verfahren == "naiv":
                    if sum(wq.values()) <= MIN_WEIGHT:
                        continue
                    yield p, q, h1, pub, Teilspiel(h1, pub, bets, wq, spiel=spiel)
                else:
                    if sum(wp.values()) <= MIN_WEIGHT:
                        continue
                    plain = Teilspiel(h1, pub, bets, wp, spiel=spiel)
                    values = opponent_values(T_full, ausgang, plain, q)
                    yield p, q, h1, pub, Teilspiel(h1, pub, bets, wp, gadget=(q, {c: Fr(v) for c, v in values.items()}), spiel=spiel)


def neu_loesen(T_full, ausgang, verfahren: str, schritte: int = 1000, loeser: str = "cfrplus", spiel=LEDUC):
    """Neues Profil: in jedem Teilspiel rechnet jede Seite für sich neu; alles Übrige bleibt die Ausgangsstrategie."""
    neu = [[list(r) for r in ausgang[p]] for p in (0, 1)]
    for p, _, _, _, sub in teilspiele(T_full, ausgang, verfahren, spiel):
        T = build(sub)
        beh = loese_teil(T, p, loeser, schritte)
        for i, key in enumerate(T.ilist[p]):
            if key[1] != "gadget":
                neu[p][T_full.ikeys[p][key]] = beh[i]
    return neu


def ausnutzbarkeit(T, st) -> tuple:
    """(Summe beider Sitze, Wert der besten Antwort von Spieler 0, von Spieler 1) in Chips je Hand. Die Summe braucht den Spielwert nicht."""
    b0, _ = S.best_response(T, st, 0)
    b1, _ = S.best_response(T, st, 1)
    return float(b0 + b1), float(b0), float(b1)
