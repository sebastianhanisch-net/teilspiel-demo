"""AppTest: Start, jede Regler-Stufe, Presets, Permalink, Verdikte, Kennzahlen aus der Datei, fehlende Datei."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import tls_constants as C
import tls_evaluation as E
import tls_messung as M

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**params) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _regler(at):
    return at.sidebar.select_slider(key="schritte_slider")


def _verdikt(at):
    """(Art, Text) des Verdikts zur Kernfrage: die Meldung, die mit **Naiv beginnt."""
    for art in ("success", "info", "warning", "error"):
        for element in getattr(at, art):
            if element.value.startswith("**Naiv"):
                return art, element.value
    raise AssertionError("kein Verdikt")


def test_start_zeigt_die_gewaehlte_zeile(tables):
    at = _app()
    assert _regler(at).value == C.DEFAULT_SCHRITTE
    row = tables["haupt"]["100"]
    assert [m.value for m in at.metric] == [E.zahl(row[n]) for n in ("unveraendert", "naiv", "sicher")]
    assert not at.error
    assert _verdikt(at) == E.verdict_neuloesen(row)


@pytest.mark.parametrize("schritte", C.SCHRITTE)
def test_jede_stufe_des_reglers(tables, schritte):
    at = _app()
    _regler(at).set_value(schritte).run()
    assert not at.exception
    row = tables["haupt"][str(schritte)]
    assert [m.value for m in at.metric] == [E.zahl(row[n]) for n in ("unveraendert", "naiv", "sicher")]
    assert _verdikt(at) == E.verdict_neuloesen(row)
    assert at.query_params["schritte"] in (str(schritte), [str(schritte)])          # je nach Streamlit-Version Text oder Liste


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    assert _regler(at).value == C.PRESETS[name]["schritte"]


@pytest.mark.parametrize("url, erwartet", [("3", 3), ("1000", 1000), ("60", 100), ("999999", 1000), ("0", 3), ("abc", 100)])
def test_permalink_rastet_ein(url, erwartet):
    assert _regler(_app(schritte=url)).value == erwartet


def test_aufklapper_und_abschnitte():
    at = _app()
    labels = [e.label for e in at.expander]
    for label in ("So funktioniert das Neulösen", "🚧 Wo die Annahmen enden", "📐 Mathematische Formulierung"):
        assert label in labels
    assert labels[-1] == "📐 Mathematische Formulierung"
    heads = [m.value for m in at.markdown if m.value.startswith("## ")]
    assert [h.split(" ", 2)[2] for h in heads] == ["Was neu gerechnet wird", "Teil A: ein Münzspiel zum Nachrechnen", "Teil B: die zweite Setzrunde in Leduc",
                                                   "Kernfrage: Hat das Neulösen geholfen oder geschadet?"]
    assert len(at.get("graphviz_chart")) == 1
    assert len(at.get("plotly_chart")) == 3


def test_muenzspiel_tabelle_und_verdikt():
    at = _app()
    text = " ".join(m.value for m in at.markdown)
    assert "| Ausgangsstrategie | 1/2 | 1/4 | 1/4 | 1/2 |" in text
    assert "| naiv neu gelöst | 1 | 0 | 0 | 3/4 |" in text
    assert "| sicher neu gelöst (viele Lösungen) | 1/2 bis 3/4 | 1/4 bis 1/2 | 0 bis 1/4 | 1/4 bis 1/2 |" in text
    assert "| Gleichgewicht | 1/4 | 3/4 | 0 | 0 |" in text
    assert any("**3/4** statt 1/2" in w.value for w in at.warning)
    assert any("= (0,68; 0,32; 0,00) mit Gewinn 0,43" in c.value for c in at.caption)


def test_ohne_datei_steht_eine_fehlermeldung_und_kein_absturz(monkeypatch):
    import streamlit as st

    monkeypatch.setattr(M, "load_tables", lambda: None)
    st.cache_data.clear()
    try:
        at = _app()
        assert [e.value for e in at.error][0].startswith("Die vorgerechneten Zahlen")
        assert not at.metric and len(at.get("plotly_chart")) == 1
    finally:
        st.cache_data.clear()
