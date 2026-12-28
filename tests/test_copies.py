"""Die wörtlichen Kopien aus der Wurzeldemo stimmen mit dem Original überein (bis auf das Modul-Präfix). Liegt das Original nicht daneben (CI), wird übersprungen."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT.parent / "verdeckte-information-demo"
MODULE = ("games", "tree", "strategy", "cfr", "seqform", "rng")


@pytest.mark.parametrize("name", MODULE)
def test_kopie_ist_woertlich(name):
    quelle = ORIGINAL / f"vdi_{name}.py"
    if not quelle.is_file():
        pytest.skip("Original nicht vorhanden")
    kopie = (ROOT / f"tls_{name}.py").read_text(encoding="utf-8").splitlines()
    assert kopie[0] == f"# Wörtliche Kopie von verdeckte-information-demo/vdi_{name}.py (nur das Modul-Präfix in den Importen geändert)"
    assert kopie[1:] == quelle.read_text(encoding="utf-8").replace("vdi_", "tls_").splitlines()


@pytest.mark.parametrize("name", MODULE)
def test_jede_kopie_hat_die_herkunftszeile(name):
    assert (ROOT / f"tls_{name}.py").read_text(encoding="utf-8").startswith(f"# Wörtliche Kopie von verdeckte-information-demo/vdi_{name}.py")
