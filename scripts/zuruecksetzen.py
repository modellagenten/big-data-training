#!/usr/bin/env python3
"""Setzt die Lab-Ergebnisse zurueck: meldet alle Tabellen der Schemas bronze,
silver und gold in Trino ab und loescht deren Dateien im Bucket.
Die Rohdaten (s3://lakehouse/roh) bleiben erhalten.

    .venv/bin/python scripts/zuruecksetzen.py              alle Lab-Schemas
    .venv/bin/python scripts/zuruecksetzen.py silver gold  nur diese
    .venv/bin/python scripts/zuruecksetzen.py --ja ...     ohne Rueckfrage
"""

import subprocess
import sys
from pathlib import Path

import trino

SCHEMAS = ["bronze", "silver", "gold"]
DIR = Path(__file__).resolve().parent


def main(argv: list[str]) -> None:
    ja = "--ja" in argv
    ziele = [a for a in argv if not a.startswith("--")] or SCHEMAS
    if not ja:
        antwort = input(f"Schemas {', '.join(ziele)} samt Dateien loeschen? [j/N] ")
        if antwort.strip().lower() not in ("j", "ja", "y"):
            print("Abgebrochen.")
            return
    cur = trino.dbapi.connect(host="localhost", port=8085, user="admin", catalog="delta").cursor()
    for schema in ziele:
        cur.execute(f"SELECT table_name, table_type FROM delta.information_schema.tables WHERE table_schema = '{schema}'")
        for tabelle, typ in cur.fetchall():
            if typ == "VIEW":
                cur.execute(f"DROP VIEW delta.{schema}.{tabelle}")
                cur.fetchall()
                print(f"gelöscht: View delta.{schema}.{tabelle}")
                continue
            cur.execute(f"CALL delta.system.unregister_table(schema_name => '{schema}', table_name => '{tabelle}')")
            cur.fetchall()
            print(f"abgemeldet: delta.{schema}.{tabelle}")
        subprocess.run([sys.executable, str(DIR / "s3.py"), "rm", f"lakehouse/{schema}"], check=False)
    # Streaming-Checkpoints gehoeren zu bronze (Lab 2)
    if "bronze" in ziele:
        subprocess.run([sys.executable, str(DIR / "s3.py"), "rm", "lakehouse/_checkpoints"], check=False)
    print("Fertig. Rohdaten unter s3://lakehouse/roh sind unveraendert.")


if __name__ == "__main__":
    main(sys.argv[1:])
