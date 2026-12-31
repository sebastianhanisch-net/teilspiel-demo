# Den Rest neu lösen: Teilspiele bei verdeckten Karten – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-teilspiel-demo.streamlit.app/)**

Stück 2 der Linie „Spiele mit verdeckter Information“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ausgangspunkt ist die
[verdeckte-information-demo](https://github.com/sebastian-hanisch/verdeckte-information-demo), die ein Gleichgewicht über das ganze Spiel auf einmal rechnet. Hier geht es um die nächste Frage:
Darf man während einer Partie **nur den Rest neu rechnen**? Vehikel sind ein Münzspiel zum Nachrechnen (Brown und Sandholm 2017) und die zweite Setzrunde von Leduc-Poker.
Alles sind Miniaturen: gezeigt wird eine einfache Form des sicheren Neulösens (Burch, Johanson, Bowling 2014); Libratus nutzt eine weiterentwickelte Variante mit geschätzten Werten.

## Warum dieses Problem

Bei verdeckten Karten kann man den Rest eines Spiels nicht gefahrlos für sich lösen: Welche Strategie dort gut ist, kann davon abhängen, was der Gegner außerhalb des Rests hätte bekommen können.
Die **Ausnutzbarkeit** misst, was die beste Antwort über den Spielwert hinaus gewinnt (in Chips je Hand, hier beide Sitze zusammen; 0 heißt nicht ausnutzbar).
**Naiv** neu gerechnet (nur der Rest als eigenes Spiel) hat keine Garantie und kann die Strategie viel schlechter machen. **Sicher** neu gerechnet (Re-solving) ist sie bei exakt gelöstem Rest
nicht schlechter; näherungsweise gelöst gilt das nur bis auf den Fehler.

## Modell

- **Münzspiel** (Brown und Sandholm, S. 2 und 4): Eine Münze (Kopf oder Zahl, je 1/2) sieht nur der Münzhalter. Er verkauft (+1/2 bei Kopf, −1/2 bei Zahl) oder spielt; spielt er, rät der Ratende Kopf, Zahl oder verzichtet (richtig: −1 für den Münzhalter, sonst +1). Ausgangsstrategie: Münzhalter spielt mit 3/4 (Kopf) und 1/2 (Zahl), Ratender 1/2, 1/4, 1/4. Gemessen wird nur die Seite des Ratenden.
- **Leduc** (wie in der Wurzeldemo): sechs Karten (Bube, Dame, König je zweimal), Einsatz 1, Setzrunde (Erhöhung 2), öffentliche Karte, Setzrunde (Erhöhung 4), höchstens zwei Erhöhungen je Runde; ein Paar mit der öffentlichen Karte schlägt alles.
- **Teilspiel:** eine Stellung nach Runde 1 (Setzverlauf und öffentliche Karte): 5 Verläufe × 3 Ränge = 15 Teilspiele, je Seite eine Rechnung, also 30 Rechnungen je Verfahren. Beide neuen Teile werden in die Ausgangsstrategie eingesetzt. Ein Teilspiel, das höchstens 10⁻¹² Gewicht erhält, bliebe wie in der Ausgangsstrategie (`MIN_WEIGHT` in `tls_teilspiel.py`); bei den fünf Ausgangsstrategien und beim exakten Gleichgewicht kommt das nicht vor.
- **Ausgangsstrategie:** Durchschnittsstrategie von CFR⁺ nach 3, 10, 30, 100 oder 1 000 Schritten auf dem vollen Leduc-Baum. Jedes Teilspiel wird mit CFR⁺ (1 000 Schritte) gelöst.
- Die Formeln stehen im Ausklapper „📐 Mathematische Formulierung“ der App.

## Methodik

- **Naiv:** annehmen, beide hätten bis hier nach der Ausgangsstrategie gespielt, daraus die Kartenverteilung ableiten, den Rest als eigenes Spiel lösen.
- **Sicher (Re-solving, Burch, Johanson, Bowling 2014):** Gewichte nur aus Zufall und eigener Reichweite; der Gegner darf je eigener Karte stattdessen den Wert nehmen, den seine beste Antwort gegen die Ausgangsstrategie erreicht hätte. Der neue Rest soll ihm nirgends mehr geben; garantiert ist das, wenn er exakt gelöst wird.

Leduc ist vorgerechnet (`tools/make_grid.py` → `data/tables.json`, mit Erzeuger-Hash), das Münzspiel rechnet die App live (in Brüchen). Die Tests rechnen Stichproben der gespeicherten Werte neu; die Gegenprobe mit LP hängt an der LP-Bibliothek (HiGHS).

## Befunde (gemessen, keine Behauptungen)

**Münzspiel** (Gewinn der besten Antwort gegen den Ratenden; Test `test_claims.py`, `test_oracle_teilspiel.py`):

| Strategie des Ratenden (Kopf, Zahl, Verzicht) | Gewinn |
|---|---|
| Ausgangsstrategie (1/2, 1/4, 1/4) | 1/2 |
| naiv neu gelöst (1, 0, 0) | 3/4 |
| sicher neu gelöst (Kopf 1/2 bis 3/4, Zahl 1/4 bis 1/2, Verzicht 0 bis 1/4) | 1/4 bis 1/2 |
| Gleichgewicht (1/4, 3/4, 0) | 0 |

Die Ausgangsstrategie selbst ist eine der sicheren Lösungen: „sicher“ verspricht, nicht zu verschlechtern, nicht zu verbessern. Das Gleichgewicht gehört nicht zu den sicheren Lösungen: Gegen jede von ihnen gewinnt die beste Antwort des Münzhalters mindestens 1/4, gegen das Gleichgewicht 0. CFR⁺ findet (1 000 Schritte) die Lösung (0,68; 0,32; 0,00) mit Gewinn 0,43.

**Leduc** (Ausnutzbarkeit, beide Sitze zusammen, Chips je Hand; 1 000 CFR⁺-Schritte je Teilspiel; Test `test_claims.py`, `test_messung.py`):

| Ausgangsstrategie (CFR⁺-Schritte) | unverändert | naiv | sicher |
|---|---|---|---|
| 3 | 3,6 | 0,71 | 2,9 |
| 10 | 1,2 | 0,28 | 0,98 |
| 30 | 0,16 | 0,25 | 0,13 |
| 100 | 0,027 | 0,24 | 0,023 |
| 1 000 | 0,00050 | 0,21 | 0,00092 |

- **In diesem Leduc mit diesem Löser** hilft naiv bei 3 und 10 Schritten mehr als sicher; bei den Stufen 30, 100 und 1 000 macht naiv die Strategie schlechter (bei 30 um 55 %, bei 100 rund 9,1-fach, bei 1 000 rund 400-fach).
- Sicher ist in vier Zeilen besser als unverändert (bei 3, 10 und 30 Schritten um rund ein Fünftel, bei 100 um 16 %, mit CFR⁺ je Teilspiel; mit LP je Teilspiel zwischen 9 und 32 %). In der Zeile 1 000 ist sicher etwas schlechter (0,00050 → 0,00092, fast doppelt so viel, absolut unter 0,001), weil der Rest nur näherungsweise gelöst ist (mit LP sind es 0,00047).
- Die Wurzeldemo nennt für dieselbe Ausgangsstrategie (CFR⁺, 1 000 Schritte) die **größere** der beiden Lücken (0,00036); hier steht die Summe beider (0,00050).

**Wo die Annahmen enden** (ebenfalls im Ausklapper der App):

| Ausgangsstrategie | naiv, 100 Teilspielschritte | naiv, 1 000 | sicher, 100 | sicher, 1 000 |
|---|---|---|---|---|
| 3 | 0,71 | 0,71 | 2,9 | 2,9 |
| 10 | 0,29 | 0,28 | 0,98 | 0,98 |
| 30 | 0,27 | 0,25 | 0,13 | 0,13 |
| 100 | 0,26 | 0,24 | 0,027 | 0,023 |
| 1 000 | 0,15 | 0,21 | 0,015 | 0,00092 |

- **Der Rest muss genau genug gelöst werden:** mit 100 statt 1 000 Schritten je Teilspiel macht sicher die Strategie nach 1 000 Schritten schlechter (0,00050 → 0,015). Auch mit 1 000 Schritten ist sicher dort etwas schlechter (0,00050 → 0,00092, siehe oben).
- **Naiv hängt am Löser und an der Schrittzahl:** nach 1 000 Schritten Ausgangsstrategie 0,15 mit 100 Teilspielschritten und 0,21 mit 1 000. Die 0,15 stammen aus noch nicht fertig gelösten Teilspielen; genauer gerechnet liegt naiv bei etwa 0,22 (mit LP 0,22).
- **Gegenprobe mit genau gelöstem Rest** (Sequenzform-LP statt CFR⁺): sicher ist in 5 von 5 Zeilen nicht schlechter als unverändert.
- **Vom exakten Gleichgewicht aus** macht naiv die Strategie ausnutzbar: 0,12 mit CFR⁺, 0,49 mit dem LP. Ein Teilspiel kann viele Gleichgewichte haben: bei der Ausgangsstrategie nach 30 Schritten liefern LP und CFR⁺ in 5 der 15 naiven Teilspiele an tatsächlich erreichten Entscheidungen Wahrscheinlichkeiten, die sich um mehr als 0,2 unterscheiden, obwohl beide das Teilspiel so gut wie lösen.
- **Rundung:** In vier Proben mit um höchstens 10⁻¹² (drei Zufalls-Seeds) bzw. 10⁻¹⁵ geänderten Auszahlungen (je Endzustand eine eigene Störung) blieb die Richtung jedes Vergleichs (naiv und sicher gegen unverändert, alle fünf Zeilen; Unterschiede unter 0,001 zählen als gleich) dieselbe. Die zweite Ziffer ist nicht sicher (bei 1 000 Schritten liegt „sicher“ in Hauptrechnung und Proben zwischen 0,00088 und 0,0010); mehr als zwei Ziffern stehen deshalb nicht da.

Zum Vergleich mit der Literatur: Burch, Johanson und Bowling (2014) messen in Leduc ab fast exaktem Gleichgewicht beim unsicheren Nachlösen (mit einem Verfahren für undominierte Lösungen) etwa 0,080 Chips je Hand **im Mittel beider Seiten** (als Summe 0,16); ihre Teilspiele sind anders geschnitten (fünf, je Setzverlauf; hier 15).

## Ehrliche Grenzen

- Ein kleines Spiel, nur die zweite Setzrunde, ein Löser. Gegen eine andere Ausgangsstrategie oder in einem anderen Spiel können naiv und sicher anders abschneiden.
- Zwei Spieler, Nullsumme; die Ausgangsstrategie und ihre Reichweiten sind bekannt.
- Verfeinerungen (Maxmargin, Reach, verschachteltes Lösen, geschätzte Werte; Brown und Sandholm 2017, Abschnitte 5 bis 7 und Anhang A) fehlen.
- Im Münzspiel stehen bei Brown und Sandholm auf S. 6 die 3/4 und 1/4 des Gleichgewichts vertauscht (S. 2 hat sie richtig).

## Befunde und Korrekturen gegenüber dem Plan

- Alle Vormesszahlen aus dem Plan sind mit dem Code der Demo wiedergekommen. Mit zwei Ziffern steht bei 100 Schritten für naiv 0,24 (im Plan 0,245).
- Neu hinzugekommen: die Gegenprobe mit LP in allen Zeilen, die Rundungsprobe mit 10⁻¹² und der Befund, dass „sicher“ mit 100 Teilspielschritten bei der besten Ausgangsstrategie schadet.
- Die Rundungsprobe ändert einzelne Werte in der zweiten Ziffer (mit 10⁻¹⁵ wird „sicher“ bei 3 Schritten 2,8 statt 2,9). Den Faktor bei 1 000 Schritten nennt die Demo nur gerundet als „rund 400-fach“, weil der kleine Nenner wackelt.

## Verifikation

- **Kern** (`test_algorithm.py`): Verläufe und Einsätze, Kartenfolgen und Reichweiten von Hand; Teilspiel ohne Neulösen eingesetzt ergibt exakt die Ausgangsstrategie; Gadget-Auszahlungen.
- **Orakel** (`test_oracle_teilspiel.py`): eigene Leduc-Regeln und eigene beste Antwort (kein Spielbaum) gegen Ausnutzbarkeit und Gegnerwerte; Sicherheitsbedingung nach dem sicheren Neulösen mit LP (Toleranz 10⁻⁶) und mit CFR⁺ (Toleranz 0,02); Münzspiel durch Abzählen eines Gitters und mit dem LP.
- **Vorgerechnetes** (`test_messung.py`): Hash, Aufbau, Stichproben neu gerechnet.
- **Zahlen** (`test_claims.py`, `test_verdicts.py`): die gemessenen Zahlen dieser README und der App-Texte.
- **Oberfläche:** AppTest (jede Regler-Stufe, jedes Preset, Permalink, fehlende Datei), Layout, Footer, Laufzeit-Importe, Modul-Neuladen, wörtliche Kopien (`test_copies.py`, überspringt sich ohne die Wurzeldemo).

Zusammen 145 Tests; der Lauf dauert einige Minuten, weil Stichproben der Leduc-Zahlen neu gerechnet werden.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `tls_games.py`, `tls_tree.py`, `tls_strategy.py`, `tls_cfr.py`, `tls_seqform.py`, `tls_rng.py` | wörtliche Kopien aus der Wurzeldemo (Spiele, Baum, beste Antwort, CFR, Sequenzform-LP, SplitMix64) |
| `tls_teilspiel.py` | Teilspiele in Leduc, naiv und sicher, Störung für die Rundungsprobe |
| `tls_muenze.py` | Münzspiel in Brüchen |
| `tls_messung.py`, `tools/make_grid.py`, `data/tables.json` | Messreihen, Erzeuger-Hash, vorgerechnete Zahlen |
| `tls_evaluation.py` | Zahlenformat, Vergleiche, Verdikte |
| `tls_constants.py`, `tls_presets.py`, `tls_layout.py`, `tls_visualization.py` | Regler, Presets und Permalink, fester Kopf, Abbildungen |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

Maxmargin, Reach, verschachteltes Lösen und geschätzte Werte (siehe oben); Abbruch vor dem Ende der Partie ist das Thema von [tiefengrenze-demo](https://sebastianhanisch-tiefengrenze-demo.streamlit.app/). Die Karten zu raten und offen zu rechnen zeigt [karten-raten-demo](https://sebastianhanisch-karten-raten-demo.streamlit.app/).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die vorgerechneten Zahlen neu erzeugen (ein Prozess, einige Minuten): `python tools/make_grid.py`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
