# Übungen: Big Data Grundlagen und Vertiefung (CEGOS)

Stand: 04.12.2026. Alle Lösungen sind im lokalen Nachbau des Coder-Workspace getestet. Ein Test im echten Workspace steht aus.

Die Notebooks (04.12.2026) übernehmen den Code der Musterlösungen. Im Nachbau mit den Lösungswerten in allen Lücken ausgeführt: Lab 0 bis 4 ohne Fehler (Laufzeiten ca. 15 s, 1 Min., 5 Min., 2 Min., 30 s), Ergebnisse wie in `loesungen/antworten.md`. Alle Doku-Links geprüft.

## Leitidee

Ein durchgehender Fall: Ein Zahlungsdienstleister baut ein Lakehouse für Kartentransaktionen. Alle Übungen arbeiten mit denselben synthetischen Daten und bauen Schicht für Schicht eine kleine Pipeline:

```
roh (CSV)  ->  bronze (Delta)  ->  silver (Delta, bereinigt)  ->  gold (Aggregat)  ->  Postgres  ->  Superset
Kafka-Events  ->  bronze (Delta, Stream)  ---^                       Trino mit Zeilen- und Spaltenschutz
```

Jede Übung setzt auf dem Ergebnis der vorherigen auf. Wer hängen bleibt, holt mit `scripts/aufholen.py <lab>` den Stand nach der vorherigen Übung (die Musterlösungen werden ausgeführt, ca. 2 Minuten bis Lab 4).

## Übersicht

| Tag | Block | Übung | Dauer |
|---|---|---|---|
| 1 (Grundlagen) | G2, G4, G5 | [Demos D1 bis D3](demos/README.md) | je 10 bis 15 Min. |
| 2 | V0 Einstieg | [Lab 0: Technik-Check](notebooks/lab0_technik_check.ipynb) | 15 Min. |
| 2 | V2 Storage und Formate | [Lab 1: Dateiformate und Delta Lake](notebooks/lab1_dateiformate_delta.ipynb) | 75 Min. |
| 2 | V3 Stream-Processing | [Lab 2: Kafka ins Lakehouse](notebooks/lab2_kafka_lakehouse.ipynb) | 75 Min. |
| 3 | V4 Batch-Processing | [Lab 3: Spark, Bronze nach Silver, KI](notebooks/lab3_bronze_silver.ipynb) | 90 Min. |
| 3 | V5 Distributed SQL | [Lab 4: Trino, Security, Superset](notebooks/lab4_trino_security.ipynb) | 60 Min. |

## Aufbau der Übungen

Jede Übung ist ein Jupyter-Notebook (Kernel "Python (Big Data CEGOS)"). Im Mittelpunkt stehen die Konzepte, nicht das Programmieren:

| Element | Was die Teilnehmenden tun |
|---|---|
| Erklärung + fertige Code-Zelle | ausführen, Ergebnis ansehen. Die Markdown-Zelle davor erklärt das Konzept und warum der Code so aussieht |
| **Beobachte:** | Fragen zum Ergebnis, zur Spark-UI, Trino-UI oder zum Datei-Browser. Werden in der Runde besprochen |
| **Du bist dran:** | 1 bis 5 Stellen je Lab mit der Lücke `___`. Ersetzen mithilfe des verlinkten Doku-Abschnitts (Typ, Option, Bedingung, Join-Art). Ungefüllt bricht die Zelle mit `NameError: name '___' is not defined` ab |
| **Zusatzaufgaben** | ohne Vorlage und ohne Code, nur Ziel und Doku-Links. Komplett in Eigenregie, für Schnelle |
| Wiederholung, Tipps & Ressourcen | Reflexionsfragen (Antwortkorridore in `loesungen/antworten.md`) und Doku-Links |

Lücken je Lab: Lab 0: `current_user`. Lab 1: zwei Schema-Typen, UPDATE-Bedingung, MERGE-Bedingung, Time-Travel-Option. Lab 2: drei Kafka-Metadatenspalten, Trigger 30 Sekunden, Feld `geraet` im Schema. Lab 3: Kennzahl ungültige Zeitstempel, `left_anti`, Broadcast-Hint, dazu drei Lücken in `lab3/bereinigung.py` und das Korrigieren der KI-Tests. Lab 4: Partitionsfilter, Zeilenfilter und Masken in `lab4/regeln.json`.

Die Teilnehmenden arbeiten direkt in den Notebooks unter `notebooks/`. Lab 2 startet den Event-Generator aus dem Notebook heraus im Hintergrund, ein zweites Terminal ist nicht nötig.

## Dateien

```
uebungen/
  demos/            Drehbuch und Code für die Demos am Grundlagentag
  notebooks/        Die Übungen: lab0_technik_check.ipynb ... lab4_trino_security.ipynb
  lab3/             bereinigung.py mit Spezifikation und drei Lücken, Ordner für eigene Tests
  lab4/             Vorlage für die Trino-Regeldatei
  ki/               Vorbereitete KI-Antworten für Lab 3 (Tests und Review, mit Fehlern)
  loesungen/        Musterlösungen (labN_loesung.py), Antwortkorridore (antworten.md)
```

Die Musterlösungen sind Python-Skripte mit Zellmarkern (`# %%`). Sie laufen als Skript (so nutzt sie `aufholen.py`) und zellenweise in VS Code. Jede Lösung ist idempotent.

Die Lösungen liegen im selben Repo, das die Teilnehmenden klonen. Wer sie vorher nicht sehen soll, bekommt sie erst nach der Übung. Dafür müsste `loesungen/` in ein eigenes Repo; `aufholen.py` bräuchte es dann trotzdem. Bisher bewusst nicht getrennt.

## Entscheidungen

| Thema | Entscheidung |
|---|---|
| Superset (Lab 4, Demo D3) | Trino veröffentlicht Gold in die Workspace-Postgres (Katalog `postgres`), Superset nutzt die vom Template angelegte Verbindung. Die Trino-Regeln wirken in Superset nicht, deshalb nur Aggregate. Das ist Diskussionspunkt in Lab 4 |
| KI-Werkzeug (Lab 3) | Keine Zugänge beim Kunden. Vorbereitete KI-Antworten in `ki/`: Tests mit zwei falschen, einem wertlosen und einem schwachen Test, dazu ein Review mit drei abzulehnenden, einem heiklen und zwei brauchbaren Vorschlägen |
| Kafka ins Lakehouse (Lab 2) | Spark Structured Streaming, weil einfacher umzusetzen. Kafka Connect als Diskussion in der Kür |
| Aufholen | `scripts/aufholen.py` |

## Ergänzungen der Umgebung für die Übungen

- Spark-Kafka-Connector, `pytest`, Korrekturdatei für das MERGE (`datengenerator/korrekturen.py`)
- Trino: dateibasierte Zugriffssteuerung (`scripts/trino-regeln.sh`), Katalog `postgres`
- Hilfsbibliothek `lib/lakehouse.py`, in jedem Notebook mit `from lakehouse import *`
- `scripts/aufholen.py`, `scripts/zuruecksetzen.py` (auch Views und Checkpoints)

## Testergebnisse im Nachbau

| Lauf | Ergebnis |
|---|---|
| Lab 1 bis 4 einzeln, vollständig | grün |
| `aufholen.py 4` ab leerem Stand, danach Lab 4 | grün, 1:46 Min. |
| Korrigierte Tests gegen Musterlösung | 20 von 20 grün |
| KI-Tests gegen Musterlösung | 2 rot (die beiden absichtlich falschen), 6 grün |
| Demos D1 bis D3 | grün |
