# Demos am Grundlagentag (Tag 1)

Vom Trainer vorgeführt, Teilnehmende können im eigenen Workspace mitklicken. Ziel ist der Aha-Effekt, nicht das Üben. Jede Demo braucht 10 bis 15 Minuten.

Vorbereitung: Workspace läuft, `scripts/pruefen.sh` grün, Notebook mit Kernel "Python (Big Data CEGOS)", Datei-Browser (Port 8888) und Trino-UI (Port 8085) in Tabs geöffnet. Der Code steht in `demos.py` (Zellen mit `# %%`), Abschnitte D1 bis D3.

---

## D1: Dateien statt Datenbank (Block G2)

**Kernbotschaft:** Unten liegen nur Dateien, oben spricht man SQL. Die Tabellenformat-Schicht (Delta) bringt Transaktionen und Historie, ist aber keine Datenbank.

| Schritt | Zeigen | Frage an die Runde |
|---|---|---|
| 1 | `transaktionen.csv` im Datei-Browser: eine Datei, ca. 37 MB | "Wie würdet ihr in dieser Datei eine Buchung ändern?" |
| 2 | CSV mit Spark als Delta schreiben (`demo/transaktionen`). Im Datei-Browser: mehrere Parquet-Dateien und der Ordner `_delta_log` | "Wo ist hier die Tabelle?" |
| 3 | Erste Commit-Datei öffnen: `add`-Einträge mit Dateinamen, Zeilenzahl, Min/Max je Spalte | |
| 4 | `UPDATE ... SET status = 'gesperrt' WHERE haendler_id = 'H00042'`. Im Ordner: neue Parquet-Dateien, alte bleiben liegen. Im Log: neue Commit-Datei mit `remove` und `add`. Im Test: 254 Zeilen geändert, dafür alle 4 Dateien (11 MB) neu geschrieben | "Was hat das UPDATE eigentlich gemacht?" |
| 5 | Time Travel: Version 0 lesen, die Sperre ist weg | |
| 6 | Abschluss: Was fehlt zur Datenbank? Kein Server, keine Indizes, keine Sperren, keine Fremdschlüssel, Transaktionen nur je Tabelle | |

## D2: Eine Abfrage, viele Dateien (Block G4)

**Kernbotschaft:** Die SQL-Engine ist austauschbar, die Daten bleiben liegen. Trino liest dieselben Dateien, die Spark geschrieben hat.

| Schritt | Zeigen | Frage an die Runde |
|---|---|---|
| 1 | `registrieren("demo", "transaktionen")`: Trino bekommt nur Name und Speicherort | "Warum muss man Trino die Tabelle erst bekannt machen?" |
| 2 | `SELECT kanal, count(*), sum(betrag) ... GROUP BY kanal` in Trino | |
| 3 | Trino-UI: Abfrage öffnen, Stages, Splits (= gelesene Dateien), gelesene Bytes | "Warum liest Trino viel weniger als die 37 MB der CSV?" (Spaltenformat, Kompression) |
| 4 | Dieselbe Tabelle partitioniert nach Monat, Filter auf einen Monat: Splits und Bytes vorher und nachher | |

## D3: Superset anbinden (Block G5)

**Kernbotschaft:** Reporting sitzt oben drauf. Einmal gesehen, wie man ein Werkzeug anbindet.

| Schritt | Zeigen |
|---|---|
| 1 | Aggregat "Umsatz je Kategorie und Monat" in Trino bilden und per `CREATE TABLE postgres.reporting.demo_umsatz AS ...` in die Workspace-Postgres veröffentlichen |
| 2 | Superset: Settings, Database Connections, die vom Template angelegte Verbindung zeigen |
| 3 | Dataset `reporting.demo_umsatz` anlegen, Balkendiagramm "Umsatz je Kategorie", speichern |
| 4 | Einordnung: Power BI und Cognos binden genauso an (Treiber, Verbindung, Dataset). Warum hier der Umweg über Postgres? (Netzwerk der Schulungsumgebung, Ausblick auf Lab 4) |

---

Aufräumen nach dem Tag: `.venv/bin/python scripts/zuruecksetzen.py --ja demo`
