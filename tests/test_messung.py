"""Die vorgerechnete Datei: Hash, Aufbau, Rundungsprobe und Stichproben neu gerechnet (CFR⁺ ist reine Gleitkomma-Arithmetik und auf jeder Plattform gleich)."""

import json

import pytest

import tls_constants as C
import tls_evaluation as E
import tls_messung as M
import tls_teilspiel as TS
from tls_tree import build


def test_hash_passt_und_datei_laedt(tables):
    assert tables["generator_hash"] == M.tables_hash()


def test_fremder_hash_oder_kaputte_datei_wird_nicht_geladen(tables, tmp_path, monkeypatch):
    f = tmp_path / "tables.json"
    monkeypatch.setattr(M, "TABLES_FILE", f)
    assert M.load_tables() is None                              # fehlt
    f.write_text("{kaputt", encoding="utf-8")
    assert M.load_tables() is None
    f.write_text(json.dumps({**tables, "generator_hash": "0" * 16}), encoding="utf-8")
    assert M.load_tables() is None
    f.write_text(json.dumps(tables), encoding="utf-8")
    assert M.load_tables() == tables


def test_aufbau(tables):
    schritte = [str(s) for s in C.SCHRITTE]
    for teil in ("haupt", "teil_100", "lp_rest"):
        assert sorted(tables[teil], key=int) == schritte
        for row in tables[teil].values():
            for name in ("unveraendert", "naiv", "sicher"):
                assert row[name] >= -1e-9
                assert sum(row[name + "_je_sitz"]) == pytest.approx(row[name], abs=1e-9)
    assert [(s["eps"], s["seed"]) for s in tables["stoerung"]] == list(C.STOERUNGEN)
    assert tables["spielwert"] == pytest.approx(-0.0856, abs=1e-3)


def test_unveraendert_ist_in_allen_reihen_gleich(tables):
    for s in map(str, C.SCHRITTE):
        u = tables["haupt"][s]["unveraendert"]
        for teil in ("teil_100", "lp_rest"):
            assert tables[teil][s]["unveraendert"] == u


@pytest.mark.parametrize("schritte", [3, 100])
def test_hauptzeile_neu_gerechnet(T, ausgang, ausgang_lang, tables, schritte):
    bp = (ausgang if schritte < 100 else ausgang_lang)[schritte]
    row = M.vergleich(T, bp, tables["spielwert"])
    gespeichert = tables["haupt"][str(schritte)]
    for name in ("unveraendert", "naiv", "sicher"):
        assert row[name] == pytest.approx(gespeichert[name], rel=1e-9)


def test_lp_zeile_neu_gerechnet_haelt_die_richtung(T, ausgang, tables):
    """Das LP kann auf einer anderen Plattform eine andere Ecke liefern: nur die Richtung wird verglichen, nicht die Zahl."""
    row = M.vergleich(T, ausgang[10], tables["spielwert"], loeser="lp")
    assert row["sicher"] <= row["unveraendert"] + 1e-9
    assert E.vergleich(row["naiv"], row["unveraendert"]) == E.vergleich(tables["lp_rest"]["10"]["naiv"], tables["lp_rest"]["10"]["unveraendert"])


def test_rundungsprobe_neu_gerechnet(tables):
    eps, seed = C.STOERUNGEN[0]
    g = TS.Gestoert(eps, seed)
    Tg = build(g)
    bp = M.blueprints(Tg, (3,))[3]
    row = M.vergleich(Tg, bp, tables["spielwert"], spiel=g)
    gespeichert = tables["stoerung"][0]["reihen"]["3"]
    for name in ("unveraendert", "naiv", "sicher"):
        assert row[name] == pytest.approx(gespeichert[name], rel=1e-6)
