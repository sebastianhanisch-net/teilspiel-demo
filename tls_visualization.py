"""Abbildungen: die Spielbaum-Skizze (Graphviz) und die Plotly-Figuren. Alle Achsen sind fest (fixedrange), damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go

import tls_constants as C
import tls_evaluation as E

LAYOUT = dict(margin=dict(l=60, r=20, t=50, b=50), legend=dict(orientation="h", yanchor="top", y=-0.25, x=0), font=dict(size=13))


def baum_dot() -> str:
    """Skizze des Leduc-Baums: die erste Runde bleibt nach der Ausgangsstrategie, die zweite wird neu gerechnet (als DOT-Text für Graphviz)."""
    fest = 'style=filled, fillcolor="#d9dce1", fontcolor="#111111"'
    neu = f'style=filled, fillcolor="{C.FARBEN["sicher"]}", fontcolor="white"'
    return f"""digraph baum {{
  bgcolor="transparent"; rankdir=LR; nodesep=0.3; ranksep=0.45;
  node [shape=box, fontname="sans-serif", fontsize=11];
  edge [color="#8a8f98", fontname="sans-serif", fontsize=10, fontcolor="#8a8f98"];
  k [label="Karten\\nausteilen", {fest}];
  r1 [label="Setzrunde 1\\n(Ausgangsstrategie)", {fest}];
  b [label="öffentliche\\nKarte", {fest}];
  r2 [label="Setzrunde 2\\nwird neu gerechnet\\n(15 Teilspiele)", {neu}];
  z [label="Ende:\\nwer gewinnt wie viel", {fest}];
  k -> r1; r1 -> b [label="keiner gibt auf"]; b -> r2; r2 -> z;
  r1 -> z [label="einer gibt auf", style=dashed];
}}"""


def _base(fig: go.Figure, title: str, height: int) -> go.Figure:
    fig.update_layout(title=dict(text=title, font=dict(size=15)), height=height, **LAYOUT)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_muenze(ausgang, naiv, sicher_spanne, gg) -> go.Figure:
    """Gewinn der besten Antwort gegen den Ratenden je Strategie; „sicher“ ist eine Spanne (dunkler Teil = Mindestwert, heller Teil = bis zum Höchstwert)."""
    lo, hi = sicher_spanne
    names = ["Ausgangsstrategie", "naiv neu gelöst", "sicher neu gelöst", "Gleichgewicht"]
    base = [float(ausgang), float(naiv), float(lo), float(gg)]
    colors = [C.FARBEN["unveraendert"], C.FARBEN["naiv"], C.FARBEN["sicher"], "#4c78a8"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=names, y=base, marker_color=colors, showlegend=False, hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.add_trace(go.Bar(x=[names[2]], y=[float(hi - lo)], base=[float(lo)], marker_color=C.FARBEN["sicher"], opacity=0.35, showlegend=False, hoverinfo="skip"))
    for x, top, label in ((names[0], ausgang, E.bruch(ausgang)), (names[1], naiv, E.bruch(naiv)),
                          (names[2], hi, f"{E.bruch(lo)} bis {E.bruch(hi)}"), (names[3], gg, E.bruch(gg))):
        fig.add_annotation(x=x, y=float(top), text=label, showarrow=False, yshift=12)
    fig.update_yaxes(title="Gewinn je Spiel gegen den Ratenden", range=[0, 0.85])
    fig.update_layout(barmode="overlay")
    return _base(fig, "Münzspiel: was die beste Antwort gegen den Ratenden gewinnt", 360)


def build_leduc_balken(row: dict) -> go.Figure:
    """Ausnutzbarkeit unverändert, naiv und sicher für eine Ausgangsstrategie (lineare Achse, Werte an den Balken)."""
    keys = ("unveraendert", "naiv", "sicher")
    top = max(row[k] for k in keys)
    fig = go.Figure(go.Bar(x=[C.NAMEN_VERFAHREN[k] for k in keys], y=[row[k] for k in keys], marker_color=[C.FARBEN[k] for k in keys],
                           hovertemplate="%{x}: %{y:.5f} Chips je Hand<extra></extra>"))
    for k in keys:
        fig.add_annotation(x=C.NAMEN_VERFAHREN[k], y=row[k], text=E.zahl(row[k]), showarrow=False, yshift=12)
    fig.update_yaxes(title="Ausnutzbarkeit (Chips je Hand)", range=[0, top * 1.18])
    fig.update_layout(showlegend=False)
    return _base(fig, "Gewählte Ausgangsstrategie", 360)


def build_leduc_kurve(reihen: dict, gewaehlt: int) -> go.Figure:
    """Ausnutzbarkeit über alle Ausgangsstrategien (logarithmische Achse); die gewählte ist grau hinterlegt."""
    xs = [str(s) for s in C.SCHRITTE]
    fig = go.Figure()
    for key, dash in (("unveraendert", "dot"), ("naiv", "solid"), ("sicher", "solid")):
        fig.add_trace(go.Scatter(x=xs, y=[reihen[s][key] for s in xs], mode="lines+markers", name=C.NAMEN_VERFAHREN[key], line=dict(color=C.FARBEN[key], dash=dash),
                                 hovertemplate="%{y:.5f}<extra>" + C.NAMEN_VERFAHREN[key] + "</extra>"))
    pos = C.SCHRITTE.index(gewaehlt)
    fig.add_vrect(x0=pos - 0.25, x1=pos + 0.25, fillcolor="rgba(128,128,128,0.15)", line_width=0)
    fig.update_xaxes(title="CFR⁺-Schritte der Ausgangsstrategie", type="category")
    fig.update_yaxes(title="Ausnutzbarkeit (logarithmisch)", type="log")
    return _base(fig, "Alle fünf Ausgangsstrategien", 400)
