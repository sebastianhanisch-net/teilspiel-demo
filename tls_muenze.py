"""Teil A: das Münzspiel aus Brown und Sandholm (2017, S. 2 und 4), in Brüchen und von Hand nachrechenbar.

Eine Münze fällt auf Kopf oder Zahl (je 1/2); nur der erste Spieler (der Münzhalter) sieht sie. Er verkauft sie („Verkaufen“: +0,5 bei Kopf, −0,5 bei Zahl für ihn)
oder spielt („Spielen“). Dann rät der zweite Spieler (der Ratende) „Kopf“, „Zahl“ oder verzichtet: Rät er richtig, bekommt der Münzhalter −1, sonst +1; beim
Verzicht bekommt er +1. Nullsumme, der Ratende bekommt das Negative.

Die Strategie des Ratenden ist `y` = (Kopf, Zahl, Verzicht). Gemessen wird in Teil A nur, was die beste Antwort des Münzhalters gegen den Ratenden gewinnt
(Spielwert 0). Die Gleichgewichtsbedingung und die Sicherheitsbedingung sind dieselbe Aufgabe: die Menge aller y, gegen die „Spielen“ dem Münzhalter höchstens eine
vorgegebene Grenze bringt. Das rechnet `menge` aus den Ecken des zulässigen Bereichs, in Brüchen."""

from fractions import Fraction as Fr

import tls_cfr as CF
from tls_tree import build

MUENZEN = ("Kopf", "Zahl")
RATEN = ("Kopf", "Zahl", "Verzicht")
# Auszahlung an den Münzhalter nach „Spielen“: Zeile Münze, Spalte Rat (BS17, Bild 1a).
AUSZAHLUNG = ((Fr(-1), Fr(1), Fr(1)), (Fr(1), Fr(-1), Fr(1)))
VERKAUF = (Fr(1, 2), Fr(-1, 2))                                  # Wert von „Verkaufen“ für den Münzhalter bei Kopf und Zahl

# Ausgangsstrategie aus BS17, Bild 2 (S. 4): Münzhalter „Spielen“ mit 3/4 (Kopf) und 1/2 (Zahl); Ratender 1/2, 1/4, 1/4.
SPIELEN_AUSGANG = (Fr(3, 4), Fr(1, 2))
RATEN_AUSGANG = (Fr(1, 2), Fr(1, 4), Fr(1, 4))


def spielen_wert(y, muenze: int) -> Fr:
    """Was „Spielen“ dem Münzhalter bei dieser Münze gegen y bringt."""
    return sum(y[a] * AUSZAHLUNG[muenze][a] for a in range(3))


def gewinn(y) -> Fr:
    """Gewinn der besten Antwort des Münzhalters gegen y, im Mittel über beide Münzen (über den Spielwert 0 hinaus)."""
    return sum(max(VERKAUF[c], spielen_wert(y, c)) for c in range(2)) / 2


def gewichte_naiv(spielen=SPIELEN_AUSGANG) -> tuple:
    """Die Münzverteilung nach „Spielen“, wenn beide bis hier nach der Ausgangsstrategie gespielt haben."""
    w = [spielen[c] / 2 for c in range(2)]
    total = sum(w)
    return (w[0] / total, w[1] / total)


def rate_wert(weights, a: int) -> Fr:
    """Was der Ratende mit dem festen Rat `a` bei der Münzverteilung `weights` bekommt."""
    return -sum(weights[c] * AUSZAHLUNG[c][a] for c in range(2))


def loese_naiv(spielen=SPIELEN_AUSGANG) -> tuple:
    """Naiv: der Rest ist ein eigenes Spiel, also der beste feste Rat gegen die Münzverteilung. Rückgabe (y, Liste der Rat-Werte). Bei Gleichstand ein Fehler."""
    w = gewichte_naiv(spielen)
    values = [rate_wert(w, a) for a in range(3)]
    best = max(values)
    idx = [a for a in range(3) if values[a] == best]
    assert len(idx) == 1, "naive Lösung nicht eindeutig"
    return tuple(Fr(1) if a == idx[0] else Fr(0) for a in range(3)), values


def _ecken(grenzen):
    """Ecken der Menge {y ≥ 0, Σ y = 1, Spielen-Wert_c(y) ≤ grenzen[c]} in Brüchen (je zwei der fünf Ungleichungen aktiv)."""
    rows = [((Fr(-1), Fr(0), Fr(0)), Fr(0)), ((Fr(0), Fr(-1), Fr(0)), Fr(0)), ((Fr(0), Fr(0), Fr(-1)), Fr(0))]
    rows += [(tuple(AUSZAHLUNG[c]), grenzen[c]) for c in range(2)]
    out = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            y = _loese3(((Fr(1), Fr(1), Fr(1)), rows[i][0], rows[j][0]), (Fr(1), rows[i][1], rows[j][1]))
            if y is None or y in out:
                continue
            if all(sum(a * v for a, v in zip(row, y)) <= b for row, b in rows):
                out.append(y)
    return out


def _loese3(matrix, rhs):
    """3×3-Gleichungssystem in Brüchen (Cramer); None, wenn singulär."""
    def det(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    d = det(matrix)
    if d == 0:
        return None
    out = []
    for k in range(3):
        m = [list(r) for r in matrix]
        for i in range(3):
            m[i][k] = rhs[i]
        out.append(det(m) / d)
    return tuple(out)


def menge(grenzen) -> dict:
    """Alle y, gegen die „Spielen“ höchstens `grenzen` bringt: Ecken, Spanne je Aktion und Spanne des Gewinns der besten Antwort.

    `gewinn` ist in y konvex; das Maximum liegt an einer Ecke. Liegen alle Ecken auf derselben Seite jedes Knicks (Spielen ≥ oder ≤ Verkaufen), ist er auf der Menge
    linear, und auch das Minimum liegt an einer Ecke. Das wird geprüft (AssertionError sonst)."""
    ecken = _ecken(grenzen)
    for c in range(2):
        diffs = [spielen_wert(y, c) - VERKAUF[c] for y in ecken]
        assert all(d >= 0 for d in diffs) or all(d <= 0 for d in diffs), "Gewinn nicht linear auf der Menge"
    return {"ecken": ecken,
            "spanne": [(min(y[a] for y in ecken), max(y[a] for y in ecken)) for a in range(3)],
            "gewinn": (min(map(gewinn, ecken)), max(map(gewinn, ecken)))}


def alternativwerte(y=RATEN_AUSGANG) -> tuple:
    """Wert, den der Münzhalter mit der besten Antwort im Teilspiel gegen y erreicht (dort kann er nur spielen): die Grenze für das sichere Neulösen."""
    return (spielen_wert(y, 0), spielen_wert(y, 1))


def menge_sicher(y=RATEN_AUSGANG) -> dict:
    return menge(alternativwerte(y))


def gleichgewicht() -> tuple:
    """Die eine Strategie, gegen die „Spielen“ nie mehr bringt als „Verkaufen“."""
    ecken = menge(VERKAUF)["ecken"]
    assert len(ecken) == 1, "Gleichgewicht nicht eindeutig"
    return ecken[0]


class Gadget:
    """Das sichere Neulösen als Spiel (für die CFR⁺-Lösung): Zufall über die Münze (nur Zufall und die eigene Reichweite des Ratenden, beide 1/2), der Münzhalter nimmt
    den Alternativwert („t“) oder spielt („f“), dann rät der Ratende."""

    def __init__(self, grenzen):
        self.grenzen = grenzen

    def root(self):
        return (None, "", "")

    def kind(self, s):
        muenze, wahl, rat = s
        if muenze is None:
            return "c"
        if wahl == "":
            return "p"
        if wahl == "t":
            return "t"
        return "p" if rat == "" else "t"

    def chance(self, s):
        return [(c, Fr(1, 2), (c, "", "")) for c in range(2)]

    def player(self, s):
        return 0 if s[1] == "" else 1

    def actions(self, s):
        return ("t", "f") if s[1] == "" else RATEN

    def child(self, s, a):
        return (s[0], a, "") if s[1] == "" else (s[0], s[1], a)

    def infokey(self, s, p):
        return (p, s[0]) if p == 0 else (p, "rat")

    def payoff0(self, s):
        muenze, wahl, rat = s
        return self.grenzen[muenze] if wahl == "t" else AUSZAHLUNG[muenze][RATEN.index(rat)]


def cfr_sicher(y=RATEN_AUSGANG, schritte: int = 1000) -> tuple:
    """Die Lösung, die CFR⁺ (Durchschnitt nach `schritte` Schritten) im Gadget findet: eine von vielen. Als (Kopf, Zahl, Verzicht) in Gleitkomma."""
    T = build(Gadget(alternativwerte(y)))
    solver = CF.CFRSolver(T, "cfrplus")
    for _ in range(schritte):
        solver.step()
    return tuple(solver.average()[1][0])


def runden(y) -> tuple:
    """Gleitkomma-Strategie als Brüche mit Nenner 10⁶ (für Gewinn und Anzeige)."""
    return tuple(Fr(round(v * 10 ** 6), 10 ** 6) for v in y)
