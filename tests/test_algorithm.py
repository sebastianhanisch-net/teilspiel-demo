"""Kern von Hand: Teilspiele, Gewichte, Gadget, Einsetzen und Störung."""

from fractions import Fraction as Fr

import tls_strategy as S
import tls_teilspiel as TS
from tls_tree import build


def test_verlaeufe_der_ersten_runde_und_ihre_einsaetze():
    # Von Hand: cc je 1; rc je 3; crc je 3; rrc je 5; crrc je 5 (Anfangseinsatz 1, Erhöhung in Runde 1 um 2).
    assert TS.round1_states() == {"cc": (1, 1), "rc": (3, 3), "crc": (3, 3), "rrc": (5, 5), "crrc": (5, 5)}


def test_kartenfolgen_haben_zusammen_wahrscheinlichkeit_eins():
    deals = TS.public_deals()
    assert len(deals) == 24                                    # 27 Kartentripel ohne die 3, in denen alle drei den gleichen Rang hätten
    assert sum(p for _, _, p in deals) == 1
    assert dict(((priv, c), p) for priv, c, p in deals)[((0, 0), 1)] == Fr(1, 3) * Fr(1, 5) * Fr(1, 2)


def test_reichweite_der_ersten_runde(T):
    st = S.uniform_strategy(T, exact=False)
    assert TS.reach_round1(T, st, 0, 0, "cc") == 0.5           # nur das Schieben von Spieler 0
    assert TS.reach_round1(T, st, 1, 0, "cc") == 0.5
    assert TS.reach_round1(T, st, 0, 1, "crc") == 0.5 * (1 / 3)  # schieben (1 von 2), dann mitgehen (1 von 3)
    assert TS.reach_round1(T, st, 0, 1, "rrc") == 0.5 * 0.5      # erhöhen, dann nach der Gegenerhöhung mitgehen (nur noch passen oder mitgehen)
    assert TS.reach_round1(T, st, 1, 1, "rc") == 1 / 3          # auf die Erhöhung: passen, mitgehen, erhöhen


def test_je_fuenfzehn_teilspiele_und_dreissig_rechnungen(T, ausgang):
    for verfahren in ("naiv", "sicher"):
        liste = list(TS.teilspiele(T, ausgang[3], verfahren))
        assert len(liste) == 30
        assert len({(h1, pub) for _, _, h1, pub, _ in liste}) == 15


def test_teilspiel_ohne_neuloesen_eingesetzt_ist_die_ausgangsstrategie(T, ausgang):
    bp = ausgang[10]
    for verfahren in ("naiv", "sicher"):
        neu = [[list(r) for r in bp[p]] for p in (0, 1)]
        for p, _, _, _, sub in TS.teilspiele(T, bp, verfahren):
            Tsub = build(sub)
            beh = TS.blueprint_on(T, bp, Tsub)[p]
            for i, key in enumerate(Tsub.ilist[p]):
                if key[1] != "gadget":
                    neu[p][T.ikeys[p][key]] = beh[i]
        assert neu == bp


def test_gadget_wurzel_und_ausstieg(T, ausgang):
    p, q, h1, pub, sub = next(x for x in TS.teilspiele(T, ausgang[3], "sicher"))
    karte = next(iter(sub.w))
    assert sum(sub.w.values()) == 1
    assert sub.kind(("G", karte, None)) == "p" and sub.player(("G", karte, None)) == q
    assert sub.actions(("G", karte, None)) == ("t", "f")
    wert = sub.gadget[1][karte[q]]
    assert sub.payoff0(("T", karte)) == (wert if q == 0 else -wert)
    assert sub.infokey(("G", karte, None), q) == (q, "gadget", karte[q])


def test_gewichte_naiv_und_sicher_unterscheiden_sich_um_die_reichweite_des_gegners(T, ausgang):
    bp = ausgang[3]
    naiv = {(p, h1, pub): sub.w for p, _, h1, pub, sub in TS.teilspiele(T, bp, "naiv")}
    sicher = {(p, h1, pub): sub.w for p, _, h1, pub, sub in TS.teilspiele(T, bp, "sicher")}
    for key in sicher:
        p, h1, pub = key
        q = 1 - p
        deals = [(priv, pr) for priv, c, pr in TS.public_deals() if c == pub]
        for priv, _ in deals:
            r_q = Fr(TS.reach_round1(T, bp, q, priv[q], h1))
            assert naiv[key][priv] * sum(sicher[key][pv] * Fr(TS.reach_round1(T, bp, q, pv[q], h1)) for pv, _ in deals) == sicher[key][priv] * r_q


def test_stoerung_ist_klein_und_haengt_nur_am_zustand(T):
    g = TS.Gestoert(1e-12, 1)
    Tg = build(g)
    assert Tg.n == T.n and Tg.kind == T.kind
    for h in range(T.n):
        if T.kind[h] == "t":
            assert abs(Tg.pay[h] - T.pay[h]) <= Fr(1e-12)
    zustand = ((0, 1), 2, 2, "cc", 1, 1, "cc")
    assert g.payoff0(zustand) == TS.Gestoert(1e-12, 1).payoff0(zustand)
    assert g.payoff0(zustand) != TS.Gestoert(1e-12, 2).payoff0(zustand)
    enden = TS.end_states()
    assert len(set(enden)) == len(enden) == sum(k == "t" for k in T.kind)
    assert len({g.payoff0(s) - TS.LEDUC.payoff0(s) for s in enden}) == len(enden)        # jeder Endzustand hat eine eigene Störung
