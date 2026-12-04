#!/usr/bin/env python3
"""Kleine S3-Hilfe (pyarrow), damit kein mc/aws-CLI noetig ist.

    s3.py bucket <name>                 Bucket anlegen (falls fehlt)
    s3.py upload <lokal> <bucket/pfad>  Verzeichnis hochladen, nur neue oder
                                        geaenderte Dateien (Groessenvergleich)
    s3.py ls <bucket/pfad>              Inhalt auflisten
    s3.py rm <bucket/pfad>              Pfad rekursiv loeschen

Zugangsdaten aus .state/s3.env (schreibt init.sh) oder der Umgebung.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))

from pyarrow import fs  # noqa: E402

from lakehouse import s3_dateisystem  # noqa: E402


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        sys.exit(2)
    s3, cmd = s3_dateisystem(), argv[0]
    if cmd == "bucket":
        s3.create_dir(argv[1])
        print(f"Bucket {argv[1]} bereit")
    elif cmd == "upload":
        quelle, ziel = Path(argv[1]), argv[2].rstrip("/")
        try:
            vorhanden = {i.path: i.size for i in s3.get_file_info(fs.FileSelector(ziel, recursive=True))}
        except FileNotFoundError:
            vorhanden = {}
        neu = alt = 0
        for f in sorted(quelle.rglob("*")):
            if not f.is_file():
                continue
            ziel_datei = f"{ziel}/{f.relative_to(quelle).as_posix()}"
            if vorhanden.get(ziel_datei) == f.stat().st_size:
                alt += 1
                continue
            fs.copy_files(str(f), ziel_datei,
                          source_filesystem=fs.LocalFileSystem(), destination_filesystem=s3)
            neu += 1
        print(f"s3://{ziel}: {neu} Dateien hochgeladen, {alt} unveraendert")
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
