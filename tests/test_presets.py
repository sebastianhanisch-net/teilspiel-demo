"""Presets: vollständig, gültige Werte, Standard-Preset gleich Standardeinstellung; Einrasten der Adresszeile."""

import tls_constants as C
import tls_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]
        assert preset["schritte"] in C.SCHRITTE


def test_standard_preset_ist_die_voreinstellung():
    assert C.PRESETS[C.PRESET_STANDARD]["schritte"] == C.DEFAULT_SCHRITTE == 100
    assert next(iter(C.PRESETS)) == C.PRESET_STANDARD


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_einrasten_auf_die_naechste_stufe():
    assert P.einrasten(100, C.SCHRITTE) == 100
    assert P.einrasten(4, C.SCHRITTE) == 3
    assert P.einrasten(60, C.SCHRITTE) == 100
    assert P.einrasten(50, C.SCHRITTE) == 30
    assert P.einrasten(10 ** 9, C.SCHRITTE) == 1000
    assert P.einrasten(0, C.SCHRITTE) == 3
    assert P.einrasten(-5, C.SCHRITTE) == 3
