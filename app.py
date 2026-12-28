"""Den Rest neu lösen: Teilspiele bei verdeckten Karten - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Teil A: das Münzspiel aus Brown und Sandholm (2017), in Brüchen und live gerechnet. Teil B: die zweite Setzrunde von Leduc-Poker, vorgerechnet (tools/make_grid.py).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import pandas  # noqa: F401  (vor Plotly laden: beim Kaltstart sah Plotly sonst ein halb geladenes pandas)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import tls_constants as C
import tls_evaluation as E
import tls_messung as M
import tls_muenze as MZ
from tls_layout import dunkles_design, kopf_css
from tls_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from tls_visualization import baum_dot, build_leduc_balken, build_leduc_kurve, build_muenze

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Den Rest neu lösen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _muenze():
    naiv, rat_werte = MZ.loese_naiv()
    sicher = MZ.menge_sicher()
    gg = MZ.gleichgewicht()
    cfr = MZ.runden(MZ.cfr_sicher(schritte=C.MUENZE_SCHRITTE))
    return naiv, rat_werte, sicher, gg, cfr


@st.cache_data(show_spinner=False)
def _tables(stamp):
    return M.load_tables()


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in tls_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Den Rest neu lösen: Teilspiele bei verdeckten Karten")
st.markdown(
    """
**Darf man während einer Partie nur den Rest neu rechnen?** Bei verdeckten Karten kann die beste Strategie im Rest davon abhängen, was der Gegner **außerhalb** des Rests hätte bekommen
können. Wer das vergisst (**naiv**), kann eine gute Strategie viel schlechter machen. **Sicher** neu gelöst ist sie bei exakt gelöstem Rest nicht schlechter; näherungsweise gelöst gilt das nur bis auf den Fehler. Weiter unten:
ein Spiel zum Nachrechnen, ein Messvergleich in einem kleinen Poker, **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das Neulösen", expanded=True):
    st.markdown(
        """
1. **Ausgangsstrategie:** Vor der Partie liegt eine Strategie für das ganze Spiel vor, meist nur näherungsweise. Wie weit sie vom Gleichgewicht entfernt ist, misst die **Ausnutzbarkeit**:
   was die beste Antwort über den Spielwert hinaus gewinnt, in Chips je Hand, beide Sitze zusammen. 0 heißt: nicht ausnutzbar.
2. **Naiv:** Man nimmt an, beide hätten bis hierher nach der Ausgangsstrategie gespielt, leitet daraus ab, mit welchen Karten beide hier sind, und löst den Rest als eigenes Spiel.
3. **Sicher (Re-solving):** Die Karten des Gegners werden nicht geraten. Er darf vor dem Rest je eigener Karte wählen: hineingehen oder den Wert nehmen, den er gegen die Ausgangsstrategie
   dort erreicht hätte. Die neue Strategie soll ihm also in keinem Fall mehr geben als vorher; garantiert ist das, wenn der Rest exakt gelöst wird.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    schritte = st.select_slider(
        "Ausgangsstrategie (CFR⁺-Schritte)", options=list(C.SCHRITTE), key="schritte_slider",
        help="So viele Schritte hat das Verfahren CFR⁺ für die Ausgangsstrategie gerechnet. Wenige Schritte: stark ausnutzbar; viele: kaum ausnutzbar. Gilt für Teil B (Leduc).",
    )
    lo, hi = bounds("schritte_slider")
    st.caption(f"Teil A (Münzspiel) hängt nicht am Regler; Teil B zeigt {lo} bis {hi} Schritte.")

sync_query_params({"schritte_slider": int(schritte)})

# --- Kopf: Baum -----------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🌳 Was neu gerechnet wird")
st.graphviz_chart(baum_dot(), width="stretch")
st.caption("Grau: bleibt nach der Ausgangsstrategie. Grün: wird während der Partie neu gerechnet. Ein Teilspiel ist eine Stellung nach der ersten Setzrunde: ihr Setzverlauf und die öffentliche Karte.")

# --- Teil A ---------------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🪙 Teil A: ein Münzspiel zum Nachrechnen")
st.markdown(
    """
Eine Münze fällt auf **Kopf** oder **Zahl**; nur der **Münzhalter** sieht sie. Er **verkauft** (er bekommt +1/2 bei Kopf, −1/2 bei Zahl) oder **spielt**. Spielt er, rät der **Ratende**
Kopf, Zahl oder verzichtet: rät er richtig, bekommt der Münzhalter −1, sonst +1; beim Verzicht bekommt er +1. Die Werte sind Gewinne des Münzhalters, der Ratende bekommt das Negative
(Spiel aus Brown und Sandholm 2017, S. 2 und 4). Gemessen wird hier **nur, was die beste Antwort gegen den Ratenden gewinnt** (Spielwert 0).

Die Ausgangsstrategie: Der Münzhalter spielt bei Kopf mit 3/4, bei Zahl mit 1/2 (sonst verkauft er). Der Ratende sagt Kopf 1/2, Zahl 1/4, Verzicht 1/4.
"""
)

naiv_y, rat_werte, sicher, gg, cfr_y = _muenze()
spanne = sicher["spanne"]
gewinn_ausgang, gewinn_naiv, gewinn_gg = MZ.gewinn(MZ.RATEN_AUSGANG), MZ.gewinn(naiv_y), MZ.gewinn(gg)
b = E.bruch


def _span(pair):
    return b(pair[0]) if pair[0] == pair[1] else f"{b(pair[0])} bis {b(pair[1])}"


st.markdown(
    f"""
| der Ratende | Kopf | Zahl | Verzicht | Gewinn der besten Antwort |
|---|---|---|---|---|
| Ausgangsstrategie | {b(MZ.RATEN_AUSGANG[0])} | {b(MZ.RATEN_AUSGANG[1])} | {b(MZ.RATEN_AUSGANG[2])} | {b(gewinn_ausgang)} |
| naiv neu gelöst | {b(naiv_y[0])} | {b(naiv_y[1])} | {b(naiv_y[2])} | {b(gewinn_naiv)} |
| sicher neu gelöst (viele Lösungen) | {_span(spanne[0])} | {_span(spanne[1])} | {_span(spanne[2])} | {_span(sicher["gewinn"])} |
| Gleichgewicht | {b(gg[0])} | {b(gg[1])} | {b(gg[2])} | {b(gewinn_gg)} |
"""
)
st.plotly_chart(build_muenze(gewinn_ausgang, gewinn_naiv, sicher["gewinn"], gewinn_gg), width="stretch", key="muenze_chart")

w = MZ.gewichte_naiv()
links, rechts = st.columns(2)
with links:
    st.markdown("### Naiv")
    st.markdown(
        f"""
**1. Wer ist hier?** Der Münzhalter hat gespielt. Kopf: 1/2 · 3/4, Zahl: 1/2 · 1/2, zusammen also Kopf **{b(w[0])}**, Zahl **{b(w[1])}**.

**2. Bester Rat in diesem eigenen Spiel:** Kopf bringt {b(rat_werte[0])}, Zahl {b(rat_werte[1])}, Verzicht {b(rat_werte[2])}. Also immer **Kopf**.

**3. Im ganzen Spiel:** Bei Kopf verkauft der Münzhalter jetzt (+1/2 statt −1), bei Zahl spielt er (+1 statt −1/2). Im Mittel **{b(gewinn_naiv)}**.
"""
    )
with rechts:
    st.markdown("### Sicher")
    alt = MZ.alternativwerte()
    st.markdown(
        f"""
**1. Was hätte er bekommen?** Gegen die Ausgangsstrategie bringt Spielen bei Kopf {b(alt[0])}, bei Zahl {b(alt[1])}. Diese Werte darf er sich stattdessen auszahlen lassen.

**2. Die neue Strategie darf nicht mehr hergeben:** Spielen bringt bei Kopf 1 − 2·(Anteil Kopf) ≤ {b(alt[0])}, also Kopf mindestens {b(spanne[0][0])}; bei Zahl 1 − 2·(Anteil Zahl) ≤ {b(alt[1])}, also Zahl mindestens {b(spanne[1][0])}.

**3. Im ganzen Spiel:** Die beste Antwort gewinnt 3/4 − (Anteil Zahl), also **{b(sicher["gewinn"][0])} bis {b(sicher["gewinn"][1])}**. Die Ausgangsstrategie selbst ist eine dieser Lösungen.
"""
    )
    st.caption(
        f"Welche Lösung ein Verfahren findet, ist offen. CFR⁺ ({E.tausender(C.MUENZE_SCHRITTE)} Schritte) findet hier (Kopf, Zahl, Verzicht) = "
        f"({E.de(float(cfr_y[0]), 2)}; {E.de(float(cfr_y[1]), 2)}; {E.de(float(cfr_y[2]), 2)}) mit Gewinn {E.de(float(MZ.gewinn(cfr_y)), 2)}."
    )

kind, text = E.verdict_muenze(gewinn_ausgang, gewinn_naiv, sicher["gewinn"])
getattr(st, kind)(text)
st.markdown(
    f"Das **Gleichgewicht** ({b(gg[0])}, {b(gg[1])}, {b(gg[2])}) hängt am Wert des Verkaufens: Es macht den Münzhalter bei beiden Münzen gleichgültig zwischen Verkaufen und Spielen. "
    "Genau diese Werte, die außerhalb des Rests liegen, sieht die naive Lösung nicht."
)

# --- Teil B ---------------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🃏 Teil B: die zweite Setzrunde in Leduc")
st.markdown(
    """
**Leduc** ist ein kleines Poker: sechs Karten (Bube, Dame, König je zweimal), Einsatz 1, jeder bekommt eine Karte, Setzrunde (Erhöhung um 2), dann eine öffentliche Karte und eine zweite Setzrunde
(Erhöhung um 4), höchstens zwei Erhöhungen je Runde. Ein Paar mit der öffentlichen Karte schlägt alles, sonst gewinnt die höhere Karte. Die **Ausgangsstrategie** stammt aus CFR⁺ mit wenigen
oder vielen Schritten; in Runde 2 rechnet jede Seite für sich neu (15 Teilspiele, je 1 000 CFR⁺-Schritte), dann wird zusammengesetzt. Hier zählt die **Summe beider Sitze**.
"""
)

tables = _tables(M.tables_hash())
if tables is None:
    st.error("Die vorgerechneten Zahlen (data/tables.json) fehlen oder passen nicht zum Code. Bitte `python tools/make_grid.py` ausführen.")
else:
    haupt = tables["haupt"]
    row = haupt[str(schritte)]
    m1, m2, m3 = st.columns(3)
    m1.metric("Unverändert", E.zahl(row["unveraendert"]), help="Ausnutzbarkeit der Ausgangsstrategie, Chips je Hand, beide Sitze zusammen.")
    for spalte, name, label in ((m2, "naiv", "Naiv neu gelöst"), (m3, "sicher", "Sicher neu gelöst")):
        gleich = E.vergleich(row[name], row["unveraendert"]) == "gleich"
        d = row[name] - row["unveraendert"]
        unterschied = ("+" if d > 0 else "-") + E.zahl(abs(d)) + (f" (unter {E.de(C.TOL_GLEICH, 3)})" if gleich else "")
        spalte.metric(label, E.zahl(row[name]), delta=unterschied, delta_color="off" if gleich else "inverse")
    links, rechts = st.columns([1, 2])
    with links:
        st.plotly_chart(build_leduc_balken(row), width="stretch", key="balken_chart")
    with rechts:
        st.plotly_chart(build_leduc_kurve(haupt, int(schritte)), width="stretch", key="kurve_chart")
    st.caption(
        f"Die [verdeckte-information-demo](https://sebastianhanisch-verdeckte-information-demo.streamlit.app/) nennt für Leduc die größere der beiden Lücken (CFR⁺ 1 000 Schritte: "
        f"{E.zahl(tables['max_luecke']['1000'])}); hier steht die Summe beider ({E.zahl(haupt['1000']['unveraendert'])})."
    )

# --- Kernfrage ------------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Hat das Neulösen geholfen oder geschadet?")
if tables is None:
    st.info("Ohne die vorgerechneten Zahlen kein Verdikt.")
else:
    kind, text = E.verdict_neuloesen(row)
    getattr(st, kind)(text)
    zaehl = E.zaehlung(haupt)
    st.markdown(
        f"Über die fünf Ausgangsstrategien: **naiv** hilft in {zaehl['naiv']['besser']} von 5 und schadet in {zaehl['naiv']['schlechter']} von 5; **sicher** hilft in {zaehl['sicher']['besser']} von 5 "
        f"und ist in {zaehl['sicher']['gleich']} von 5 leicht schlechter (Unterschied unter {E.de(C.TOL_GLEICH, 3)} Chips). Gemessen in diesem Leduc mit diesem Löser."
    )

st.markdown("---")

# --- Grenzen --------------------------------------------------------------------------------------------------------------------------------------------

with st.expander("🚧 Wo die Annahmen enden"):
    if tables is not None:
        kurz, lp, glg = tables["teil_100"], tables["lp_rest"], tables["gleichgewicht"]
        zeilen = "\n".join(
            f"| {E.tausender(s)} | {E.zahl(haupt[str(s)]['unveraendert'])} | {E.zahl(kurz[str(s)]['naiv'])} | {E.zahl(haupt[str(s)]['naiv'])} | {E.zahl(kurz[str(s)]['sicher'])} | {E.zahl(haupt[str(s)]['sicher'])} |"
            for s in C.SCHRITTE
        )
        st.markdown(
            f"""
**Der Rest muss genau genug gelöst werden.** Weniger Schritte je Teilspiel ({C.TEIL_SCHRITTE_KURZ} statt {C.TEIL_SCHRITTE}):

| Schritte Ausgang | unverändert | naiv, {C.TEIL_SCHRITTE_KURZ} | naiv, {C.TEIL_SCHRITTE} | sicher, {C.TEIL_SCHRITTE_KURZ} | sicher, {C.TEIL_SCHRITTE} |
|---|---|---|---|---|---|
{zeilen}

Bei der sehr guten Ausgangsstrategie macht **sicher** mit nur {C.TEIL_SCHRITTE_KURZ} Schritten je Teilspiel die Strategie schlechter ({E.zahl(haupt['1000']['unveraendert'])} → {E.zahl(kurz['1000']['sicher'])}):
Die Garantie gilt für einen exakt gelösten Rest. Auch mit {E.tausender(C.TEIL_SCHRITTE)} Schritten ist sicher dort etwas schlechter ({E.zahl(haupt['1000']['unveraendert'])} → {E.zahl(haupt['1000']['sicher'])}; mit LP {E.zahl(lp['1000']['sicher'])}).

**Naiv hängt am Löser und an der Schrittzahl.** Bei 1 000 Schritten Ausgangsstrategie: {E.zahl(kurz['1000']['naiv'])} mit {C.TEIL_SCHRITTE_KURZ} Schritten je Teilspiel, {E.zahl(haupt['1000']['naiv'])} mit {E.tausender(C.TEIL_SCHRITTE)}.
Die {E.zahl(kurz['1000']['naiv'])} stammen aus noch nicht fertig gelösten Teilspielen; genauer gerechnet liegt naiv bei etwa 0,22 (mit LP {E.zahl(lp['1000']['naiv'])}). Dass auch die Wahl unter vielen Gleichgewichten zählen kann,
zeigt die Probe vom exakten Gleichgewicht unten.

**Gegenprobe mit genau gelöstem Rest** (Sequenzform-LP statt CFR⁺): sicher ist in keiner der fünf Zeilen schlechter als unverändert. Vom exakten Gleichgewicht aus macht naiv die Strategie ausnutzbar:
{E.zahl(glg['cfrplus']['naiv'])} mit CFR⁺, {E.zahl(glg['lp']['naiv'])} mit dem LP.

**Rundung:** In vier Proben mit um höchstens 10⁻¹² bzw. 10⁻¹⁵ geänderten Auszahlungen blieb die Richtung jedes Vergleichs (naiv und sicher gegen unverändert, alle fünf Zeilen; Unterschiede unter {E.de(C.TOL_GLEICH, 3)} zählen als gleich) dieselbe. Mehr als zwei Ziffern stehen deshalb nicht da.
"""
        )
    st.markdown(
        """
**Annahmen:** zwei Spieler, Nullsumme. Die Ausgangsstrategie ist bekannt, und man weiß, mit welchen Wahrscheinlichkeiten sie bis hierher geführt hat. Jede Seite rechnet für sich.

**Grenzen:** Ein kleines Spiel, nur die zweite Setzrunde, ein Löser (CFR⁺). Gegen eine andere Ausgangsstrategie oder in einem anderen Spiel können naiv und sicher anders abschneiden. Gezeigt ist eine einfache Form des sicheren
Neulösens (Burch u. a.) im Kleinen; Libratus nutzt eine weiterentwickelte Variante mit geschätzten Werten. Verfeinerungen wie Maxmargin, Reach, verschachteltes Lösen und geschätzte Werte (Brown und Sandholm 2017, Abschnitte 4 bis 7 und Anhang A) fehlen.
Wo man vor dem Ende abbricht, ist das Thema des Stücks [Tiefengrenze](https://sebastianhanisch-tiefengrenze-demo.streamlit.app/).

**Bekannte Unsicherheiten:** Die zweite Ziffer ist nicht sicher: bei 1 000 Schritten liegt „sicher“ in Hauptrechnung und Rundungsproben zwischen 0,00088 und 0,0010. Burch, Johanson und Bowling (2014) messen in Leduc ab fast exaktem Gleichgewicht beim unsicheren Nachlösen (mit einem Verfahren für undominierte Lösungen) etwa 0,080 Chips je Hand
im Mittel beider Seiten (als Summe 0,16), mit anders geschnittenen Teilspielen (fünf, je Setzverlauf; hier 15, je Verlauf und öffentlicher Karte).
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Ausnutzbarkeit.** Für ein Nullsummenspiel mit Spielwert $v$ (an Spieler 0) und Strategien $\sigma_0, \sigma_1$:
$$\varepsilon(\sigma) = \Big(\max_{\sigma_0'} u_0(\sigma_0', \sigma_1) - v\Big) + \Big(\max_{\sigma_1'} u_1(\sigma_0, \sigma_1') + v\Big).$$

**Teilspiel.** Ein öffentlicher Zustand nach Runde 1; $h$ läuft über die Kartenverteilungen an seiner Wurzel. $\pi_p^{\sigma}(h)$ ist die Wahrscheinlichkeit, mit der Spieler $p$ mit seinen Zügen bis dorthin kommt, $\pi_c(h)$ die der Karten.

**Naiv** (Spieler $p$ rechnet): Wurzelverteilung proportional zu $\pi_c(h)\,\pi_p^{\sigma}(h)\,\pi_{1-p}^{\sigma}(h)$; der Rest wird als eigenes Spiel gelöst.

**Sicher:** Wurzelverteilung proportional zu $\pi_c(h)\,\pi_p^{\sigma}(h)$. Der Gegner sieht seine Karte $I$ und wählt: hinein, oder den Wert
$v_I = \mathrm{CBV}^{\sigma_p}(I)$, den seine kontrafaktische beste Antwort gegen die Ausgangsstrategie dort erreicht. Gelöst wird dieses ergänzte Spiel; nur Spieler $p$s Teil wird übernommen.

**Garantie** (Burch, Johanson, Bowling 2014, Satz 1): Liegt für jede Karte des Gegners der Wert seiner besten Antwort gegen die neue Teilstrategie nicht über $v_I$, ist die Ausnutzbarkeit nicht höher als vorher.
Bei näherungsweise gelöstem Teilspiel gilt das nur bis auf den Fehler.

**Literatur.** N. Brown, T. Sandholm: *Safe and Nested Subgame Solving for Imperfect-Information Games*, NIPS 2017, arXiv 1705.02955. N. Burch, M. Johanson, M. Bowling: *Solving Imperfect Information Games
Using Decomposition*, AAAI 2014, arXiv 1303.4441. Im Münzspiel stehen bei Brown und Sandholm auf S. 6 die Wahrscheinlichkeiten 3/4 und 1/4 des Gleichgewichts vertauscht (S. 2 hat sie richtig).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
