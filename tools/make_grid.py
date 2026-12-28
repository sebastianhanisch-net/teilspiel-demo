"""Rechnet die Messreihen für Teil B (Leduc) neu und schreibt data/tables.json samt Erzeuger-Hash.

Aufruf (im Demo-Ordner, mit dem Test-venv):  python tools/make_grid.py
Ein Prozess, einige Minuten. Die Dateien aus tls_messung.TABLE_SOURCES dürfen sich danach nicht mehr ändern, sonst passt der Hash nicht (tests/test_messung.py
schlägt an, die App zeigt die Reihen dann nicht)."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tls_messung as M  # noqa: E402


def main():
    start = time.time()

    def log(*parts):
        print(f"{time.time() - start:6.0f} s ", *parts, flush=True)

    payload = M.compute(log)
    M.write_tables(payload)
    print(f"geschrieben: {M.TABLES_FILE}  ({time.time() - start:.0f} s, Hash {payload['generator_hash']})")


if __name__ == "__main__":
    main()
