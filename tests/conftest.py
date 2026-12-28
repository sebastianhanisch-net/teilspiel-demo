"""Gemeinsame Fixtures: der volle Leduc-Baum und Ausgangsstrategien aus kurzen und langen CFR⁺-Läufen (je Testprozess einmal gerechnet)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tls_messung as M  # noqa: E402
import tls_teilspiel as TS  # noqa: E402
from tls_tree import build  # noqa: E402


@pytest.fixture(scope="session")
def T():
    return build(TS.LEDUC)


@pytest.fixture(scope="session")
def ausgang(T):
    """Ausgangsstrategien nach 3, 10 und 30 Schritten (schnell)."""
    return M.blueprints(T, (3, 10, 30))


@pytest.fixture(scope="session")
def ausgang_lang(T):
    """Ausgangsstrategien nach 100 und 1 000 Schritten (etwa 10 bis 20 s)."""
    return M.blueprints(T, (100, 1000))


@pytest.fixture(scope="session")
def tables():
    data = M.load_tables()
    assert data is not None, "data/tables.json fehlt oder ist veraltet: python tools/make_grid.py"
    return data
