"""Formatierung, Einordnung der Vergleiche und Verdikt-Texte (reine Funktionen, an gesetzten Werten getestet)."""

import math

import tls_constants as C


def de(x: float, decimals: int) -> str:
    return f"{x:.{decimals}f}".replace(".", ",")


def tausender(n: int) -> str:
    """1000 → „1 000“."""
    return f"{n:,}".replace(",", " ")


def zaehlung(haupt: dict) -> dict:
    """Wie oft naiv und sicher über alle Ausgangsstrategien helfen, schaden oder praktisch gleich sind: {Verfahren: {Art: Zahl}}."""
    out = {name: {"besser": 0, "gleich": 0, "schlechter": 0} for name in ("naiv", "sicher")}
    for row in haupt.values():
        for name in out:
            out[name][vergleich(row[name], row["unveraendert"])] += 1
    return out


def zahl(x: float) -> str:
    """Zwei gültige Ziffern mit Dezimalkomma (mehr halten die Rundungsprobe nicht aus): 3,6 · 0,71 · 0,027 · 0,00050."""
    if x == 0 or abs(x) < 1e-9:
        return "0"
    rounded = round(x, 1 - math.floor(math.log10(abs(x))))
    decimals = max(0, 1 - math.floor(math.log10(abs(rounded))))
    return de(rounded, decimals)


def vergleich(neu: float, alt: float, tol: float = C.TOL_GLEICH) -> str:
    """„gleich“ (Unterschied unter der Schwelle), „besser“ (weniger ausnutzbar) oder „schlechter“."""
    if abs(neu - alt) < tol:
        return "gleich"
    return "besser" if neu < alt else "schlechter"


def aenderung(neu: float, alt: float) -> str:
    """Die Größe der Änderung in Worten: „80 % weniger“, „55 % mehr“ oder „rund 9,1-fach“ (ab dem Doppelten), ab dem Hundertfachen auf Hunderter gerundet."""
    if neu < alt:
        return f"{round(100 * (alt - neu) / alt)} % weniger"
    faktor = neu / alt
    if faktor >= 100:                    # so große Faktoren hängen an der zweiten Ziffer des kleinen Nenners: nur auf Hunderter gerundet
        return f"rund {round(faktor / 100) * 100}-fach"
    if faktor >= 2:
        return f"rund {zahl(faktor)}-fach"
    return f"{round(100 * (faktor - 1))} % mehr"


def satz_verfahren(name: str, neu: float, alt: float) -> str:
    """Ein Satz je Verfahren: geholfen, geschadet oder (Unterschied unter der Schwelle) etwas besser oder schlechter, mit den Werten."""
    art = vergleich(neu, alt)
    werte = f"{zahl(alt)} → {zahl(neu)} Chips je Hand"
    if art == "gleich":
        if neu == alt:
            return f"**{name} ändert nichts:** {werte}."
        richtung = "schlechter" if neu > alt else "besser"
        return f"**{name} ist etwas {richtung}:** {werte}, {aenderung(neu, alt)} (absolut unter {de(C.TOL_GLEICH, 3)})."
    if art == "besser":
        return f"**{name} hat geholfen:** {werte}, {aenderung(neu, alt)}."
    return f"**{name} hat geschadet:** {werte}, {aenderung(neu, alt)}."


def verdict_neuloesen(row: dict) -> tuple:
    """Verdikt zur Kernfrage als (Art, Text): row = {"unveraendert", "naiv", "sicher"} (Ausnutzbarkeit, Summe beider Sitze)."""
    alt, naiv, sicher = row["unveraendert"], row["naiv"], row["sicher"]
    a_naiv, a_sicher = vergleich(naiv, alt), vergleich(sicher, alt)
    text = f"{satz_verfahren('Naiv', naiv, alt)} {satz_verfahren('Sicher', sicher, alt)}"
    if sicher > alt:
        text += " Die Garantie für „sicher“ gilt für einen exakt gelösten Rest."
    if a_naiv == "schlechter" or a_sicher == "schlechter":
        return "warning", text
    if a_naiv == "besser" and a_sicher == "besser":
        zusatz = ""
        if naiv < sicher:
            zusatz = " Hier hilft **naiv mehr als sicher**: eine Garantie, dass das so bleibt, hat naiv nicht."
        return "success", text + zusatz
    return "info", text


def verdict_muenze(ausgang, naiv, sicher_spanne) -> tuple:
    """Verdikt zum Münzspiel: Gewinne der besten Antwort (Brüche)."""
    lo, hi = sicher_spanne
    text = (f"Naiv neu gelöst gewinnt die beste Antwort **{bruch(naiv)}** statt {bruch(ausgang)}: das Neulösen hat geschadet. "
            f"Sicher neu gelöst sind es je nach Lösung **{bruch(lo)} bis {bruch(hi)}**: nie mehr als vorher, aber nicht unbedingt weniger.")
    return ("warning" if naiv > ausgang else "info"), text


def bruch(x) -> str:
    """Bruch als „3/4“, ganze Zahl ohne Nenner."""
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def richtungen(reihen: dict) -> dict:
    """{Schritte: (Richtung naiv, Richtung sicher)} gegen „unverändert“, für die Rundungsprobe."""
    return {s: (vergleich(r["naiv"], r["unveraendert"]), vergleich(r["sicher"], r["unveraendert"])) for s, r in reihen.items()}
