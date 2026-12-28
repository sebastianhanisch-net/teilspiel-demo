"""Konstanten: Regler, Rechenschritte, Schwellen, Farben und Presets."""

SCHRITTE = (3, 10, 30, 100, 1000)          # CFR⁺-Schritte der Ausgangsstrategie (Regler)
DEFAULT_SCHRITTE = 100
TEIL_SCHRITTE = 1000                       # CFR⁺-Schritte je Teilspiel (30 Teilspiel-Rechnungen je Verfahren)
TEIL_SCHRITTE_KURZ = 100                   # Vergleich: ungenauer gerechneter Rest
TOL_GLEICH = 0.001                         # Unterschiede darunter (Chips je Hand) zählen als „gleich“ (absolute Schwelle; im Verhältnis kann der Unterschied groß sein)
STOERUNGEN = ((1e-12, 1), (1e-12, 2), (1e-12, 3), (1e-15, 1))   # Rundungsprobe: (größte Änderung der Auszahlungen, Zufalls-Seed)
MUENZE_SCHRITTE = 1000                     # CFR⁺-Schritte im Gadget des Münzspiels

NAMEN_VERFAHREN = {"unveraendert": "unverändert", "naiv": "naiv", "sicher": "sicher"}
FARBEN = {"unveraendert": "#8a8f98", "naiv": "#d9822b", "sicher": "#2F6B65"}

PRESET_STANDARD = "Naiv schadet, sicher hilft"
PRESETS = {
    PRESET_STANDARD: {"schritte": DEFAULT_SCHRITTE},
    "Schlechte Strategie, naiv hilft mehr": {"schritte": 3},
    "Sehr gute Strategie": {"schritte": 1000},
}
PRESET_HELP = {
    PRESET_STANDARD: "100 CFR⁺-Schritte: naives Neurechnen macht die Strategie etwa neunfach ausnutzbarer, sicheres etwas weniger ausnutzbar.",
    "Schlechte Strategie, naiv hilft mehr": "3 CFR⁺-Schritte: beide helfen, das naive Neurechnen mehr.",
    "Sehr gute Strategie": "1 000 CFR⁺-Schritte: naiv macht die Strategie weit ausnutzbarer, sicher ist etwas schlechter (0,00050 → 0,00092, absolut unter 0,001 Chips).",
}
