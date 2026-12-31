"""Jede Zahl aus README und App-Texten: aus data/tables.json bzw. live gerechnet, und wörtlich in der README gesucht.

Dass die Datei selbst zum Code passt, prüft tests/test_messung.py (Hash und Stichproben)."""

from fractions import Fraction as Fr
from pathlib import Path

import pytest

import tls_constants as C
import tls_evaluation as E
import tls_messung as M
import tls_muenze as MZ
import tls_strategy as S
import tls_teilspiel as TS
from tls_tree import build

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
SCHRITTE = [str(s) for s in C.SCHRITTE]


def _zeile(*zellen):
    return "| " + " | ".join(zellen) + " |"


# --- Münzspiel ---------------------------------------------------------------------------------------------------------------------------------------------

def test_muenzspiel_gewinne_und_spannen():
    assert MZ.gewinn(MZ.RATEN_AUSGANG) == Fr(1, 2)
    naiv, werte = MZ.loese_naiv()
    assert naiv == (1, 0, 0) and MZ.gewinn(naiv) == Fr(3, 4)
    assert MZ.gewichte_naiv() == (Fr(3, 5), Fr(2, 5)) and werte == [Fr(1, 5), Fr(-1, 5), Fr(-1, 1)]
    sicher = MZ.menge_sicher()
    assert sicher["spanne"] == [(Fr(1, 2), Fr(3, 4)), (Fr(1, 4), Fr(1, 2)), (0, Fr(1, 4))]
    assert sicher["gewinn"] == (Fr(1, 4), Fr(1, 2))
    assert MZ.alternativwerte() == (0, Fr(1, 2))
    assert MZ.RATEN_AUSGANG in sicher["ecken"]                                       # die Ausgangsstrategie selbst ist eine sichere Lösung
    assert MZ.gleichgewicht() == (Fr(1, 4), Fr(3, 4), 0) and MZ.gewinn(MZ.gleichgewicht()) == 0
    for y in sicher["ecken"]:
        assert MZ.gewinn(y) == Fr(3, 4) - y[1]                                       # „3/4 − Anteil Zahl“ auf der sicheren Menge


def test_muenzspiel_tabelle_in_der_readme():
    for zeile in ("| Ausgangsstrategie (1/2, 1/4, 1/4) | 1/2 |", "| naiv neu gelöst (1, 0, 0) | 3/4 |",
                  "| sicher neu gelöst (Kopf 1/2 bis 3/4, Zahl 1/4 bis 1/2, Verzicht 0 bis 1/4) | 1/4 bis 1/2 |", "| Gleichgewicht (1/4, 3/4, 0) | 0 |"):
        assert zeile in README


def test_muenzspiel_gleichgewicht_ist_keine_sichere_loesung():
    sicher = MZ.menge_sicher()
    assert sicher["spanne"][1][1] < MZ.gleichgewicht()[1]                            # Anteil „Zahl“: höchstens 1/2, im Gleichgewicht 3/4
    assert sicher["gewinn"][0] == Fr(1, 4) and MZ.gewinn(MZ.gleichgewicht()) == 0
    assert "Gegen jede von ihnen gewinnt die beste Antwort des Münzhalters mindestens 1/4, gegen das Gleichgewicht 0" in README


def test_muenzspiel_cfr_loesung():
    y = MZ.runden(MZ.cfr_sicher(schritte=C.MUENZE_SCHRITTE))
    assert tuple(E.de(float(v), 2) for v in y) == ("0,68", "0,32", "0,00")
    assert E.de(float(MZ.gewinn(y)), 2) == "0,43"
    assert "(0,68; 0,32; 0,00) mit Gewinn 0,43" in README


def test_muenzspiel_ausgangsstrategie_texte():
    assert MZ.SPIELEN_AUSGANG == (Fr(3, 4), Fr(1, 2)) and MZ.RATEN_AUSGANG == (Fr(1, 2), Fr(1, 4), Fr(1, 4))
    assert MZ.VERKAUF == (Fr(1, 2), Fr(-1, 2))


# --- Leduc -------------------------------------------------------------------------------------------------------------------------------------------------

def test_kein_teilspiel_wird_uebersprungen(T, ausgang, ausgang_lang):
    """README: die Gewichtsschwelle greift bei keiner gemessenen Ausgangsstrategie, je Verfahren sind es 30 Rechnungen."""
    assert TS.MIN_WEIGHT == Fr(1, 10 ** 12)
    exakt, _ = M.lp_gleichgewicht(T)
    for profil in (*ausgang.values(), *ausgang_lang.values(), exakt):
        for verfahren in ("naiv", "sicher"):
            assert sum(1 for _ in TS.teilspiele(T, profil, verfahren)) == 30
    assert "höchstens 10⁻¹² Gewicht" in README and "kommt das nicht vor" in README


def test_haupttabelle_in_der_readme(tables):
    haupt = tables["haupt"]
    for s in SCHRITTE:
        r = haupt[s]
        assert _zeile(E.tausender(int(s)), E.zahl(r["unveraendert"]), E.zahl(r["naiv"]), E.zahl(r["sicher"])) in README


def test_haupttabelle_werte(tables):
    haupt = tables["haupt"]
    erwartet = {"3": ("3,6", "0,71", "2,9"), "10": ("1,2", "0,28", "0,98"), "30": ("0,16", "0,25", "0,13"),
                "100": ("0,027", "0,24", "0,023"), "1000": ("0,00050", "0,21", "0,00092")}
    for s, werte in erwartet.items():
        assert tuple(E.zahl(haupt[s][n]) for n in ("unveraendert", "naiv", "sicher")) == werte


def test_wer_hilft_und_wer_schadet(tables):
    haupt = tables["haupt"]
    for s in ("3", "10"):
        r = haupt[s]
        assert r["naiv"] < r["sicher"] < r["unveraendert"]                          # naiv hilft mehr als sicher
    for s in ("30", "100", "1000"):
        assert E.vergleich(haupt[s]["naiv"], haupt[s]["unveraendert"]) == "schlechter"
    for s in ("3", "10", "30", "100"):
        assert E.vergleich(haupt[s]["sicher"], haupt[s]["unveraendert"]) == "besser"
    assert E.vergleich(haupt["1000"]["sicher"], haupt["1000"]["unveraendert"]) == "gleich"          # absolut unter der Schwelle ...
    assert 1.8 < haupt["1000"]["sicher"] / haupt["1000"]["unveraendert"] < 2                        # ... aber fast doppelt so ausnutzbar
    assert "(0,00050 → 0,00092, fast doppelt so viel, absolut unter 0,001)" in README
    assert "(0,00050 → 0,00092, absolut unter 0,001 Chips)" in C.PRESET_HELP["Sehr gute Strategie"]
    z = E.zaehlung(haupt)
    assert z["naiv"] == {"besser": 2, "gleich": 0, "schlechter": 3} and z["sicher"] == {"besser": 4, "gleich": 1, "schlechter": 0}


def test_groessen_der_aenderungen(tables):
    haupt = tables["haupt"]
    worte = {s: E.aenderung(haupt[s]["naiv"], haupt[s]["unveraendert"]) for s in ("30", "100", "1000")}
    assert worte == {"30": "55 % mehr", "100": "rund 9,1-fach", "1000": "rund 400-fach"}
    assert "um 55 %, bei 100 rund 9,1-fach, bei 1 000 rund 400-fach" in README
    sicher = {s: E.aenderung(haupt[s]["sicher"], haupt[s]["unveraendert"]) for s in ("3", "10", "30", "100")}
    assert sicher == {"3": "19 % weniger", "10": "20 % weniger", "30": "20 % weniger", "100": "16 % weniger"}
    assert "bei 3, 10 und 30 Schritten um rund ein Fünftel, bei 100 um 16 %" in README


def test_die_aenderungen_halten_auch_in_der_rundungsprobe(tables):
    """„rund ein Fünftel“ (18 bis 22 %), „16 %“, „55 %“, „9,1-fach“ und „rund 400-fach“ gelten in der Hauptrechnung und in allen vier Störungen."""
    for reihen in [tables["haupt"]] + [lauf["reihen"] for lauf in tables["stoerung"]]:
        for s in ("3", "10", "30"):
            r = reihen[s]
            assert 0.18 <= 1 - r["sicher"] / r["unveraendert"] <= 0.22
        assert round(100 * (1 - reihen["100"]["sicher"] / reihen["100"]["unveraendert"])) == 16
        assert round(100 * (reihen["30"]["naiv"] / reihen["30"]["unveraendert"] - 1)) == 55
        assert round(reihen["100"]["naiv"] / reihen["100"]["unveraendert"], 1) == 9.1
        assert E.aenderung(reihen["1000"]["naiv"], reihen["1000"]["unveraendert"]) == "rund 400-fach"


def test_luecke_wie_in_der_wurzeldemo(tables):
    """Die Wurzeldemo nennt für CFR⁺ nach 1 000 Schritten in Leduc die größere Lücke 3,6·10⁻⁴; hier steht die Summe."""
    luecke = tables["max_luecke"]["1000"]
    assert f"{luecke:.1e}".replace(".", ",") == "3,6e-04"
    assert f"die **größere** der beiden Lücken ({E.zahl(luecke)})" in README
    assert E.zahl(tables["haupt"]["1000"]["unveraendert"]) == "0,00050"


def test_tabelle_wo_die_annahmen_enden(tables):
    haupt, kurz = tables["haupt"], tables["teil_100"]
    for s in SCHRITTE:
        assert _zeile(E.tausender(int(s)), E.zahl(kurz[s]["naiv"]), E.zahl(haupt[s]["naiv"]), E.zahl(kurz[s]["sicher"]), E.zahl(haupt[s]["sicher"])) in README


def test_ungenau_geloest_schadet_sicher(tables):
    haupt, kurz = tables["haupt"], tables["teil_100"]
    assert E.vergleich(kurz["1000"]["sicher"], haupt["1000"]["unveraendert"]) == "schlechter"
    assert f"(0,00050 → {E.zahl(kurz['1000']['sicher'])})" in README
    assert [E.vergleich(kurz[s]["sicher"], kurz[s]["unveraendert"]) for s in SCHRITTE].count("schlechter") == 1
    assert f"{E.zahl(kurz['1000']['naiv'])} mit 100 Teilspielschritten und {E.zahl(haupt['1000']['naiv'])} mit 1 000" in README
    assert kurz["1000"]["naiv"] < haupt["1000"]["naiv"]                              # mit noch nicht fertig gelösten Teilspielen kleiner


def test_gegenprobe_mit_lp(tables):
    lp = tables["lp_rest"]
    assert sum(lp[s]["sicher"] <= lp[s]["unveraendert"] + 1e-9 for s in SCHRITTE) == 5
    assert "sicher ist in 5 von 5 Zeilen nicht schlechter als unverändert" in README
    assert E.zahl(lp["1000"]["sicher"]) == "0,00047" and "(mit LP sind es 0,00047)" in README
    anteile = [round(100 * (1 - lp[s]["sicher"] / lp[s]["unveraendert"])) for s in ("3", "10", "30", "100")]
    assert (min(anteile), max(anteile)) == (9, 32) and "mit LP je Teilspiel zwischen 9 und 32 %" in README
    assert E.zahl(lp["1000"]["naiv"]) == "0,22" and "genauer gerechnet liegt naiv bei etwa 0,22 (mit LP 0,22)" in README
    glg = tables["gleichgewicht"]
    assert E.zahl(glg["cfrplus"]["naiv"]) == "0,12" and E.zahl(glg["lp"]["naiv"]) == "0,49"
    assert glg["cfrplus"]["unveraendert"] == pytest.approx(0, abs=1e-9) and glg["lp"]["unveraendert"] == pytest.approx(0, abs=1e-9)
    assert "0,12 mit CFR⁺, 0,49 mit dem LP" in README


def _erreicht(T, st):
    """Wahrscheinlichkeit, mit der jede Informationsmenge unter dem Profil `st` erreicht wird: {Spieler: {Nummer: Wahrscheinlichkeit}}."""
    reach, out = [0.0] * T.n, [dict.fromkeys(range(len(st[p])), 0.0) for p in (0, 1)]
    reach[0] = 1.0
    for h in range(T.n):                                                             # Eltern stehen vor ihren Kindern
        k = T.kind[h]
        if k == "t":
            continue
        if k == "c":
            probs = T.probf[h]
        else:
            probs = st[T.player[h]][T.info[h]]
            out[T.player[h]][T.info[h]] += reach[h]
        for pr, c in zip(probs, T.kids[h]):
            reach[c] = reach[h] * pr
    return out


def test_verschiedene_loesungen_in_den_teilspielen(T, ausgang):
    bp = ausgang[30]
    paare = {}
    for p, _, h1, pub, sub in TS.teilspiele(T, bp, "naiv"):
        paare.setdefault((h1, pub), {})[p] = sub
    assert len(paare) == 15
    verschieden = 0
    for subs in paare.values():
        Tsub = build(subs[0])
        lp = [TS.loese_teil(Tsub, p, "lp", 0) for p in (0, 1)]
        cfr = [TS.loese_teil(Tsub, p, "cfrplus", 1000) for p in (0, 1)]
        for st in (lp, cfr):
            b0, _ = S.best_response(Tsub, st, 0)
            b1, _ = S.best_response(Tsub, st, 1)
            assert b0 + b1 < 0.01
        r_lp, r_cfr = _erreicht(Tsub, lp), _erreicht(Tsub, cfr)
        verschieden += any(abs(a - b) > 0.2 for p in (0, 1) for i, (ra, rb) in enumerate(zip(lp[p], cfr[p]))
                           if min(r_lp[p][i], r_cfr[p][i]) > 1e-4 for a, b in zip(ra, rb))
    assert 3 <= verschieden <= 8                                                     # hier 5; die Zahl hängt an der LP-Bibliothek
    assert "in 5 der 15 naiven Teilspiele an tatsächlich erreichten Entscheidungen" in README
    assert "die sich um mehr als 0,2 unterscheiden" in README                       # die Schwelle aus der Zählung oben


def test_gleichgewicht_macht_den_muenzhalter_gleichgueltig():
    gg = MZ.gleichgewicht()
    assert (1 - 2 * gg[0], 1 - 2 * gg[1]) == MZ.VERKAUF and gg[2] == 0             # Spielen ist so viel wert wie Verkaufen


def test_rundungsprobe_beispiel_in_der_readme(tables):
    lauf = tables["stoerung"][-1]
    assert lauf["eps"] == 1e-15
    assert E.zahl(lauf["reihen"]["3"]["sicher"]) == "2,8" and E.zahl(tables["haupt"]["3"]["sicher"]) == "2,9"
    assert "mit 10⁻¹⁵ wird „sicher“ bei 3 Schritten 2,8 statt 2,9" in README


def test_rundungsprobe_haelt_jede_richtung(tables):
    haupt = E.richtungen(tables["haupt"])
    assert len(tables["stoerung"]) == 4
    for lauf in tables["stoerung"]:
        assert E.richtungen(lauf["reihen"]) == haupt
    abweichungen = [abs(lauf["reihen"][s][n] / tables["haupt"][s][n] - 1) for lauf in tables["stoerung"] for s in SCHRITTE for n in ("unveraendert", "naiv", "sicher")]
    assert any(E.zahl(lauf["reihen"][s][n]) != E.zahl(tables["haupt"][s][n]) for lauf in tables["stoerung"] for s in SCHRITTE for n in ("unveraendert", "naiv", "sicher"))
    assert max(abweichungen) < 0.3


def test_zweite_ziffer_bei_sicher_nach_1000_schritten(tables):
    werte = [r["1000"]["sicher"] for r in [tables["haupt"]] + [lauf["reihen"] for lauf in tables["stoerung"]]]
    assert (E.zahl(min(werte)), E.zahl(max(werte))) == ("0,00088", "0,0010")
    for text in (README, APP):
        assert "zwischen 0,00088 und 0,0010" in text


def test_anzahl_der_teilspiele_und_rechnungen():
    assert len(TS.round1_states()) * 3 == 15
    assert "5 Verläufe × 3 Ränge = 15 Teilspiele" in README and "30 Rechnungen" in README


def test_app_texte_passen_zu_den_konstanten():
    assert C.TEIL_SCHRITTE == 1000 and C.TEIL_SCHRITTE_KURZ == 100
    assert C.TOL_GLEICH == 0.001 and C.STOERUNGEN == ((1e-12, 1), (1e-12, 2), (1e-12, 3), (1e-15, 1))
    assert "je 1 000 CFR⁺-Schritte" in APP and "0,080 Chips je Hand" in APP
