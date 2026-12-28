"""Verdikte und Zahlenformat an von Hand gesetzten Werten: jede Schwelle und jede Zahl im Text."""

from fractions import Fraction as Fr

import pytest

import tls_constants as C
import tls_evaluation as E


@pytest.mark.parametrize("x, text", [
    (3.587, "3,6"), (0.7089, "0,71"), (2.9005, "2,9"), (0.02683, "0,027"), (0.24483, "0,24"), (0.000499, "0,00050"), (0.000923, "0,00092"), (0.1154, "0,12"),
    (0.0999, "0,10"), (9.0, "9,0"), (12.4, "12"), (420.6, "420"), (0.0, "0"), (1e-12, "0"),
])
def test_zwei_gueltige_ziffern(x, text):
    assert E.zahl(x) == text


def test_tausender_mit_leerzeichen():
    assert E.tausender(1000) == "1 000" and E.tausender(100) == "100"


def test_schwelle_praktisch_gleich():
    assert E.vergleich(0.5005, 0.5) == "gleich"                 # 0,0005 unter der Schwelle
    assert E.vergleich(0.5009999, 0.5) == "gleich"
    assert E.vergleich(0.5011, 0.5) == "schlechter"
    assert E.vergleich(0.4989, 0.5) == "besser"
    assert C.TOL_GLEICH == 0.001


@pytest.mark.parametrize("neu, alt, text", [(0.2, 1.0, "80 % weniger"), (1.55, 1.0, "55 % mehr"), (9.1, 1.0, "rund 9,1-fach"), (2.0, 1.0, "rund 2,0-fach"), (420.0, 1.0, "rund 400-fach"), (397.0, 1.0, "rund 400-fach"), (99.0, 1.0, "rund 99-fach")])
def test_aenderung_in_worten(neu, alt, text):
    assert E.aenderung(neu, alt) == text


def test_verdikt_warnt_wenn_eine_seite_schadet():
    art, text = E.verdict_neuloesen({"unveraendert": 0.027, "naiv": 0.245, "sicher": 0.0225})
    assert art == "warning"
    assert "**Naiv hat geschadet:** 0,027 → 0,24 Chips je Hand, rund 9,1-fach." in text
    assert "**Sicher hat geholfen:** 0,027 → 0,022 Chips je Hand, 17 % weniger." in text


def test_verdikt_warnt_auch_wenn_nur_sicher_schadet():
    art, text = E.verdict_neuloesen({"unveraendert": 0.0005, "naiv": 0.0004, "sicher": 0.0154})
    assert art == "warning" and "**Sicher hat geschadet:**" in text


def test_verdikt_beide_helfen_nennt_wer_mehr_hilft():
    art, text = E.verdict_neuloesen({"unveraendert": 3.6, "naiv": 0.71, "sicher": 2.9})
    assert art == "success" and "naiv mehr als sicher" in text
    art, text = E.verdict_neuloesen({"unveraendert": 3.6, "naiv": 2.9, "sicher": 0.71})
    assert art == "success" and "naiv mehr als sicher" not in text


def test_verdikt_unter_der_schwelle_ist_info_und_nennt_die_richtung():
    art, text = E.verdict_neuloesen({"unveraendert": 0.0005, "naiv": 0.0009, "sicher": 0.0009})
    assert art == "info"
    assert "**Sicher ist etwas schlechter:** 0,00050 → 0,00090 Chips je Hand, 80 % mehr (absolut unter 0,001)." in text
    assert "exakt gelösten Rest" in text
    art, text = E.verdict_neuloesen({"unveraendert": 0.0009, "naiv": 0.0009, "sicher": 0.0005})
    assert "**Naiv ändert nichts:**" in text and "**Sicher ist etwas besser:**" in text
    assert "exakt gelösten Rest" not in text


def test_verdikt_muenzspiel():
    art, text = E.verdict_muenze(Fr(1, 2), Fr(3, 4), (Fr(1, 4), Fr(1, 2)))
    assert art == "warning"
    assert "**3/4** statt 1/2" in text and "**1/4 bis 1/2**" in text and "nie mehr als vorher" in text
    assert E.verdict_muenze(Fr(1, 2), Fr(1, 2), (Fr(1, 4), Fr(1, 2)))[0] == "info"


def test_zaehlung_ueber_alle_ausgangsstrategien():
    haupt = {"a": {"unveraendert": 1.0, "naiv": 0.5, "sicher": 0.5}, "b": {"unveraendert": 0.001, "naiv": 0.2, "sicher": 0.0012}}
    z = E.zaehlung(haupt)
    assert z["naiv"] == {"besser": 1, "gleich": 0, "schlechter": 1}
    assert z["sicher"] == {"besser": 1, "gleich": 1, "schlechter": 0}


def test_richtungen():
    r = E.richtungen({"3": {"unveraendert": 1.0, "naiv": 0.5, "sicher": 1.0005}})
    assert r == {"3": ("besser", "gleich")}
