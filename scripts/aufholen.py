#!/usr/bin/env python3
"""Stellt den Stand her, den eine Übung voraussetzt, indem die Musterlösungen
der vorherigen Übungen ausgeführt werden. Für alle, die hängen geblieben sind.

    .venv/bin/python scripts/aufholen.py 2     Stand für Lab 2 (= Lab 1 fertig)
    .venv/bin/python scripts/aufholen.py 4     Stand für Lab 4 (Lab 1 bis 3)

Eigene Ergebnisse in bronze/silver/gold werden dabei überschrieben.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LOESUNGEN = REPO / "uebungen" / "loesungen"


def main(argv: list[str]) -> None:
    if not argv or not argv[0].isdigit() or not 2 <= int(argv[0]) <= 4:
        print(__doc__)
        sys.exit(2)
    ziel = int(argv[0])
    if "--ja" not in argv:
        antwort = input(f"Lab 1 bis {ziel - 1} aus den Musterlösungen ausführen? Eigene Ergebnisse "
                        f"werden überschrieben. [j/N] ")
        if antwort.strip().lower() not in ("j", "ja", "y"):
            print("Abgebrochen.")
            return
    umgebung = dict(os.environ, AUFHOLEN="1")
    for lab in range(1, ziel):
        skript = LOESUNGEN / f"lab{lab}_loesung.py"
        print(f"=== Lab {lab}: {skript.name}", flush=True)
        t0 = time.time()
        ergebnis = subprocess.run([sys.executable, str(skript)], cwd=LOESUNGEN, env=umgebung)
        if ergebnis.returncode != 0:
            print(f"Lab {lab} fehlgeschlagen (Exit {ergebnis.returncode}). Bitte Trainer fragen.")
            sys.exit(1)
        print(f"=== Lab {lab} fertig ({time.time() - t0:.0f}s)", flush=True)
    print(f"Stand für Lab {ziel} hergestellt.")


if __name__ == "__main__":
    main(sys.argv[1:])
