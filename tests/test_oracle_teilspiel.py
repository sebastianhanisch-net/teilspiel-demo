"""Orakel: die Regeln von Leduc und die beste Antwort noch einmal eigens (nur Zahlen je Karte, kein Spielbaum, keine der Kernroutinen) gegen die Demo.

Dazu die Sicherheitsbedingung des sicheren Neulösens (mit LP exakt, mit CFR⁺ bis auf eine Toleranz) und das Münzspiel durch Abzählen eines Gitters."""

from fractions import Fraction as Fr

import pytest

import tls_muenze as MZ
import tls_seqform as Q
import tls_strategy as S
import tls_teilspiel as TS
from tls_tree import build

RAISE = {1: 2, 2: 4}


def _dealprob(a, b, c=None):
    """Wahrscheinlichkeit der Ränge a (Spieler 0), b (Spieler 1) und c (öffentliche Karte) aus 6 Karten, je Rang zwei."""
    left = [2, 2, 2]
    p = left[a] / 6
    left[a] -= 1
    p *= left[b] / 5
    left[b] -= 1
    if c is not None:
        p *= left[c] / 4
    return p


def _closed(h):
    return h.endswith("cc") or h.endswith("rc")


def _actions(h):
    if h.endswith("r"):
        return ("f", "c", "r") if h.count("r") < 2 else ("f", "c")
    return ("c", "r")


def _commit(inv, h, a, rnd):
    p = len(h) % 2
    new = list(inv)
    if a == "c":
        new[p] = inv[1 - p] if h.endswith("r") else inv[p]
    elif a == "r":
        new[p] = inv[1 - p] + RAISE[rnd]
    return tuple(new)


def _pay(cards, pub, inv, me):
    mine, other = cards[me], cards[1 - me]
    rank = lambda c: (c == pub, c)
    if rank(mine) == rank(other):
        return 0.0
    return float(inv[1 - me]) if rank(mine) > rank(other) else -float(inv[me])


def _br(me, card, pub, h1, h, rnd, inv, reach, strat):
    """Kontrafaktischer Wert der besten Antwort von `me` mit Karte `card`: `reach` = {Karte des anderen: Zufall mal Reichweite des anderen}."""
    if h.endswith("f"):
        folder = (len(h) - 1) % 2
        return sum(r * (-inv[me] if folder == me else inv[1 - me]) for r in reach.values())
    if _closed(h):
        if rnd == 2:
            return sum(r * _pay({me: card, 1 - me: o}, pub, inv, me) for o, r in reach.items())
        total = 0.0
        for c in range(3):
            new = {o: r * _dealprob(*((card, o) if me == 0 else (o, card)), c) / _dealprob(*((card, o) if me == 0 else (o, card))) for o, r in reach.items()
                   if _dealprob(*((card, o) if me == 0 else (o, card))) > 0}
            total += _br(me, card, c, h, "", 2, inv, new, strat)
        return total
    p = len(h) % 2
    acts = _actions(h)
    if p == me:
        return max(_br(me, card, pub, h1, h + a, rnd, _commit(inv, h, a, rnd), reach, strat) for a in acts)
    total = 0.0
    for a in acts:
        new = {o: r * strat[(p, o, pub, h1, h)][a] for o, r in reach.items()}
        total += _br(me, card, pub, h1, h + a, rnd, _commit(inv, h, a, rnd), new, strat)
    return total


def _strategie(T, st):
    return {key: dict(zip(T.iacts[p][i], st[p][i])) for p in (0, 1) for i, key in enumerate(T.ilist[p])}


def _ausnutzbarkeit(strat):
    total = 0.0
    for me in (0, 1):
        for card in range(3):
            reach = {o: _dealprob(*((card, o) if me == 0 else (o, card))) for o in range(3)}
            total += _br(me, card, None, "", "", 1, (1, 1), {o: r for o, r in reach.items() if r > 0}, strat)
    return total


def _gegnerwerte(strat, p, h1, bets, pub, q):
    """Wie TS.opponent_values, aber hier neu gerechnet: je Karte von q der Wert seiner besten Antwort, bezogen auf das Gewicht der Kartenfolgen (Zufall mal Reichweite von p)."""
    out = {}
    for c in range(3):
        weight = {}
        for o in range(3):
            a, b = (c, o) if q == 0 else (o, c)
            r = _dealprob(a, b, pub)
            for k, x in enumerate(h1):
                if k % 2 == p:
                    r *= strat[(p, o, None, "", h1[:k])][x]
            if r > 0:
                weight[o] = r
        total = sum(weight.values())
        if total > 0:
            out[c] = _br(q, c, pub, h1, "", 2, bets, {o: r / total for o, r in weight.items()}, strat)
    return out


@pytest.mark.parametrize("schritte", [3, 30])
def test_ausnutzbarkeit_gegen_eigene_regeln(T, ausgang, schritte):
    total, _, _ = TS.ausnutzbarkeit(T, ausgang[schritte])
    assert _ausnutzbarkeit(_strategie(T, ausgang[schritte])) == pytest.approx(total, rel=1e-9)


def test_ausnutzbarkeit_der_gleichverteilung_gegen_eigene_regeln(T):
    st = S.uniform_strategy(T, exact=False)
    total, _, _ = TS.ausnutzbarkeit(T, st)
    assert _ausnutzbarkeit(_strategie(T, st)) == pytest.approx(total, rel=1e-9)


def test_gegnerwerte_gegen_eigene_regeln(T, ausgang):
    bp = ausgang[10]
    strat = _strategie(T, bp)
    runde1 = TS.round1_states()
    zahl = 0
    for p, q, h1, pub, sub in TS.teilspiele(T, bp, "sicher"):
        eigene = _gegnerwerte(strat, p, h1, runde1[h1], pub, q)
        demo = TS.opponent_values(T, bp, TS.Teilspiel(h1, pub, sub.bets, sub.w), q)
        assert set(demo) == set(eigene)
        for c in demo:
            assert demo[c] == pytest.approx(eigene[c], rel=1e-9, abs=1e-12)
        zahl += 1
    assert zahl == 30


def _verletzung(T, ausgang, neu):
    """Größte Überschreitung: wie viel mehr der Gegner je Karte im neuen Rest bekommt als vorher (über alle 30 Teilspiele)."""
    alt_s, neu_s = _strategie(T, ausgang), _strategie(T, neu)
    runde1 = TS.round1_states()
    worst = 0.0
    for p, q, h1, pub, _ in TS.teilspiele(T, ausgang, "sicher"):
        alt = _gegnerwerte(alt_s, p, h1, runde1[h1], pub, q)
        n = _gegnerwerte(neu_s, p, h1, runde1[h1], pub, q)
        worst = max([worst] + [n[c] - alt[c] for c in alt])
    return worst


@pytest.mark.parametrize("schritte", [10, 30])
def test_sichere_neuloesung_mit_lp_gibt_dem_gegner_nirgends_mehr(T, ausgang, schritte):
    neu = TS.neu_loesen(T, ausgang[schritte], "sicher", loeser="lp")
    assert _verletzung(T, ausgang[schritte], neu) < 1e-6


def test_naive_neuloesung_mit_lp_verletzt_die_bedingung(T, ausgang):
    neu = TS.neu_loesen(T, ausgang[30], "naiv", loeser="lp")
    assert _verletzung(T, ausgang[30], neu) > 0.1


def test_sichere_neuloesung_mit_cfr_haelt_die_bedingung_bis_auf_eine_toleranz(T, ausgang):
    neu = TS.neu_loesen(T, ausgang[10], "sicher")
    assert _verletzung(T, ausgang[10], neu) < 0.02


def test_ein_teilspiel_hat_mehrere_gleichgewichte(T, ausgang):
    """LP und CFR⁺ liefern in den naiven Teilspielen deutlich verschiedene Strategien, obwohl beide den Rest so gut wie ausgeglichen lösen."""
    bp = ausgang[30]
    paare = {}
    for p, _, h1, pub, sub in TS.teilspiele(T, bp, "naiv"):
        paare.setdefault((h1, pub), {})[p] = sub
    verschieden = 0
    for subs in paare.values():
        Tsub = build(subs[0])
        lp = [TS.loese_teil(Tsub, p, "lp", 0) for p in (0, 1)]
        cfr = [TS.loese_teil(Tsub, p, "cfrplus", 1000) for p in (0, 1)]
        for st, grenze in ((lp, 1e-6), (cfr, 0.01)):
            b0, _ = S.best_response(Tsub, st, 0)
            b1, _ = S.best_response(Tsub, st, 1)
            assert b0 + b1 < grenze                                    # beide lösen das Teilspiel
        verschieden += any(abs(a - b) > 0.2 for p in (0, 1) for ra, rb in zip(lp[p], cfr[p]) for a, b in zip(ra, rb))
    assert verschieden >= 8


# --- Münzspiel durch Abzählen ------------------------------------------------------------------------------------------------------------------------------

def _gitter(n=40):
    for i in range(n + 1):
        for j in range(n - i + 1):
            yield (Fr(i, n), Fr(j, n), Fr(n - i - j, n))


def _play(y, c):
    return (-y[0] + y[1] + y[2]) if c == 0 else (y[0] - y[1] + y[2])


def _gain(y):
    return (max(Fr(1, 2), _play(y, 0)) + max(Fr(-1, 2), _play(y, 1))) / 2


def test_muenzspiel_sichere_menge_durch_abzaehlen():
    alt = (_play(MZ.RATEN_AUSGANG, 0), _play(MZ.RATEN_AUSGANG, 1))
    assert alt == (0, Fr(1, 2))
    lsg = [y for y in _gitter() if _play(y, 0) <= alt[0] and _play(y, 1) <= alt[1]]
    menge = MZ.menge_sicher()
    for a in range(3):
        assert (min(y[a] for y in lsg), max(y[a] for y in lsg)) == menge["spanne"][a]
    assert (min(map(_gain, lsg)), max(map(_gain, lsg))) == menge["gewinn"]


def test_muenzspiel_gleichgewicht_ist_das_gitterminimum():
    gains = {y: _gain(y) for y in _gitter()}
    best = min(gains.values())
    assert best == 0 and [y for y, g in gains.items() if g == best] == [MZ.gleichgewicht()]


def test_muenzspiel_naiv_durch_abzaehlen():
    w = (Fr(3, 5), Fr(2, 5))
    werte = {y: -sum(w[c] * _play(y, c) for c in range(2)) for y in _gitter()}
    best = max(werte.values())
    assert [y for y, v in werte.items() if v == best] == [MZ.loese_naiv()[0]]


def test_muenzspiel_lp_und_gadget_liegen_in_der_sicheren_menge():
    T = build(MZ.Gadget(MZ.alternativwerte()))
    sf = Q.SeqForm(T)
    _, x = Q.solve_lp(sf, 1)
    y = [v for v in Q.realization_to_behavior(sf, x, 1)[0]]
    for c in range(2):
        assert _play(y, c) <= float(MZ.alternativwerte()[c]) + 1e-9
    cfr = MZ.cfr_sicher(schritte=1000)
    for c in range(2):
        assert _play(cfr, c) <= float(MZ.alternativwerte()[c]) + 1e-3
