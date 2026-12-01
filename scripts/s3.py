#!/usr/bin/env python3
"""Kleine S3-Hilfe (pyarrow), damit kein mc/aws-CLI noetig ist.

    s3.py bucket <name>                 Bucket anlegen (falls fehlt)
    s3.py upload <lokal> <bucket/pfad>  Verzeichnis hochladen (ueberschreibt)
    s3.py ls <bucket/pfad>              Inhalt auflisten
    s3.py rm <bucket/pfad>              Pfad rekursiv loeschen

Zugang aus der Umgebung: S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY
(init.sh schreibt sie nach .state/s3.env).
"""

import os
import sys
from pathlib import Path

from pyarrow import fs


def lade_zugang() -> None:
    """Liest .state/s3.env, falls die Variablen nicht gesetzt sind."""
    datei = Path(__file__).resolve().parent.parent / ".state" / "s3.env"
    if "S3_SECRET_KEY" not in os.environ and datei.exists():
        for zeile in datei.read_text().splitlines():
            if "=" in zeile:
                k, v = zeile.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def verbinde() -> fs.S3FileSystem:
    lade_zugang()
    ep = os.environ.get("S3_ENDPOINT", "http://localhost:8333")
    schema, host = ep.split("://", 1)
    return fs.S3FileSystem(
        access_key=os.environ["S3_ACCESS_KEY"],
        secret_key=os.environ["S3_SECRET_KEY"],
        endpoint_override=host, scheme=schema, region="us-east-1",
        allow_bucket_creation=True, allow_bucket_deletion=True,
    )


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        sys.exit(2)
    s3, cmd = verbinde(), argv[0]
    if cmd == "bucket":
        s3.create_dir(argv[1])
        print(f"Bucket {argv[1]} bereit")
    elif cmd == "upload":
        quelle, ziel = Path(argv[1]), argv[2].rstrip("/")
        n = 0
        for f in sorted(quelle.rglob("*")):
            if f.is_file():
                fs.copy_files(str(f), f"{ziel}/{f.relative_to(quelle).as_posix()}",
                              source_filesystem=fs.LocalFileSystem(), destination_filesystem=s3)
                n += 1
        print(f"{n} Dateien nach s3://{ziel} hochgeladen")
    elif cmd == "ls":
        for info in s3.get_file_info(fs.FileSelector(argv[1], recursive=True)):
            print(f"{info.size or 0:>12}  {info.path}")
    elif cmd == "rm":
        s3.delete_dir_contents(argv[1], missing_dir_ok=True)
        print(f"s3://{argv[1]} geleert")
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
