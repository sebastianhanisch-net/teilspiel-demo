"""Die Messreihen für Teil B (Leduc): Rechnung, Erzeuger-Hash und Laden der vorgerechneten Datei data/tables.json.

Gerechnet wird mit `python tools/make_grid.py` (einige Minuten, ein Prozess); die App liest nur die Datei. Ändert sich eine Quelldatei aus TABLE_SOURCES, passt der
Hash nicht mehr und die Datei muss neu erzeugt werden."""

import hashlib
import json
from pathlib import Path

import tls_cfr as CF
import tls_constants as C
import tls_seqform as Q
import tls_teilspiel as TS
from tls_tree import build

ROOT = Path(__file__).resolve().parent
TABLES_FILE = ROOT / "data" / "tables.json"
TABLE_SOURCES = ("tls_games.py", "tls_tree.py", "tls_strategy.py", "tls_cfr.py", "tls_seqform.py", "tls_rng.py", "tls_teilspiel.py", "tls_messung.py")


def tables_hash() -> str:
    h = hashlib.sha256()
    for name in TABLE_SOURCES:
        text = (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        h.update(name.encode() + b"\0" + text.encode("utf-8") + b"\0")
    return h.hexdigest()[:16]


def load_tables():
    """Die vorgerechneten Reihen, oder None, wenn die Datei fehlt, unlesbar ist oder zu einem anderen Rechencode gehört."""
    if not TABLES_FILE.exists():
        return None
    try:
        payload = json.loads(TABLES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if payload.get("generator_hash") == tables_hash() else None


def write_tables(payload: dict):
    TABLES_FILE.parent.mkdir(exist_ok=True)
    TABLES_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def blueprints(T, marks=C.SCHRITTE) -> dict:
    """{Schrittzahl: Ausgangsstrategie} aus einem CFR⁺-Lauf über den vollen Leduc-Baum (Durchschnittsstrategie an den Marken)."""
    solver = CF.CFRSolver(T, "cfrplus")
    out = {}
    for t in range(1, max(marks) + 1):
        solver.step()
        if t in marks:
            out[t] = solver.average()
    return out


def lp_gleichgewicht(T):
    """Das Gleichgewicht des vollen Spiels aus dem Sequenzform-LP (eines von vielen) und der Spielwert für den ersten Spieler."""
    sf = Q.SeqForm(T)
    v0, x0 = Q.solve_lp(sf, 0)
    _, x1 = Q.solve_lp(sf, 1)
    return [Q.realization_to_behavior(sf, x0, 0), Q.realization_to_behavior(sf, x1, 1)], v0


def vergleich(T, ausgang, v0: float, schritte: int = C.TEIL_SCHRITTE, loeser: str = "cfrplus", spiel=TS.LEDUC) -> dict:
    """Ausnutzbarkeit (Summe beider Sitze) unverändert, naiv und sicher neu gerechnet, dazu je Sitz die Lücke gegen den Spielwert v0."""
    row = {}
    for name, st in (("unveraendert", ausgang),
                     ("naiv", TS.neu_loesen(T, ausgang, "naiv", schritte, loeser, spiel)),
                     ("sicher", TS.neu_loesen(T, ausgang, "sicher", schritte, loeser, spiel))):
        total, b0, b1 = TS.ausnutzbarkeit(T, st)
        row[name] = total
        row[name + "_je_sitz"] = [b0 - v0, b1 + v0]
    return row


def compute(log=lambda *a: None, stoerungen=C.STOERUNGEN) -> dict:
    """Alle Reihen. `stoerungen`: [(eps, seed)] für die Rundungsprobe."""
    T = build(TS.LEDUC)
    exact, v0 = lp_gleichgewicht(T)
    bps = blueprints(T)
    log("Ausgangsstrategien fertig")
    out = {"spielwert": v0, "haupt": {}, "teil_100": {}, "lp_rest": {}, "max_luecke": {}}
    for t in C.SCHRITTE:
        row = vergleich(T, bps[t], v0)
        out["haupt"][str(t)] = row
        out["max_luecke"][str(t)] = max(row["unveraendert_je_sitz"])
        log("haupt", t, row["unveraendert"], row["naiv"], row["sicher"])
    for t in C.SCHRITTE:
        out["teil_100"][str(t)] = vergleich(T, bps[t], v0, schritte=C.TEIL_SCHRITTE_KURZ)
        log("teil_100", t)
    for t in C.SCHRITTE:
        out["lp_rest"][str(t)] = vergleich(T, bps[t], v0, loeser="lp")
        log("lp_rest", t)
    out["gleichgewicht"] = {"cfrplus": vergleich(T, exact, v0), "lp": vergleich(T, exact, v0, loeser="lp")}
    log("gleichgewicht", out["gleichgewicht"]["cfrplus"]["naiv"], out["gleichgewicht"]["lp"]["naiv"])
    out["stoerung"] = []
    for eps, seed in stoerungen:
        g = TS.Gestoert(eps, seed)
        Tg = build(g)
        gbps = blueprints(Tg)
        rows = {}
        for t in C.SCHRITTE:
            row = vergleich(Tg, gbps[t], v0, spiel=g)
            rows[str(t)] = {k: row[k] for k in ("unveraendert", "naiv", "sicher")}
            log("stoerung", eps, seed, t, row["unveraendert"], row["naiv"], row["sicher"])
        out["stoerung"].append({"eps": eps, "seed": seed, "reihen": rows})
    out["generator_hash"] = tables_hash()
    return out
