# Übungen: Big Data Grundlagen und Vertiefung (CEGOS)

Stand: 06.12.2026. Die Übungen sind im lokalen Nachbau des Coder-Workspace getestet. Ein Test im echten Workspace steht aus. Die Musterlösungen als Notebooks (06.12.2026) sind noch nicht ausgeführt.

Die Notebooks (04.12.2026) übernehmen den Code der Musterlösungen. Im Nachbau mit den Lösungswerten in allen Lücken ausgeführt: Lab 0 bis 4 ohne Fehler (Laufzeiten ca. 15 s, 1 Min., 5 Min., 2 Min., 30 s), Ergebnisse wie in den Antwortkorridoren (`antworten.md`, liegt bei den Musterlösungen). Alle Doku-Links geprüft.

## Leitidee

Ein durchgehender Fall: Ein Zahlungsdienstleister baut ein Lakehouse für Kartentransaktionen. Alle Übungen arbeiten mit denselben synthetischen Daten und bauen Schicht für Schicht eine kleine Pipeline:

```
roh (CSV)  ->  bronze (Delta)  ->  silver (Delta, bereinigt)  ->  gold (Aggregat)  ->  Postgres  ->  Superset
Kafka-Events  ->  bronze (Delta, Stream)  ---^                       Trino mit Zeilen- und Spaltenschutz
```

Jede Übung setzt auf dem Ergebnis der vorherigen auf. Wer hängen bleibt, führt die Musterlösung der vorherigen Übung mit *Run All* aus und hat danach deren Stand.

## Übersicht

| Tag | Block | Übung | Dauer |
|---|---|---|---|
| 1 (Grundlagen) | G2, G4, G5 | [Demos D1 bis D3](demos/README.md) | je 10 bis 15 Min. |
| 2 | V0 Einstieg | [Einführung Jupyter Notebook](notebooks/einfuehrung_jupyter.ipynb), für alle ohne Jupyter-Erfahrung | 20 Min. |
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
| **Du bist dran:** | Ab Lab 1 je 1 bis 5 Stellen mit der Lücke `___`. Ersetzen mithilfe des verlinkten Doku-Abschnitts (Typ, Option, Bedingung, Join-Art). Ungefüllt bricht die Zelle mit `NameError: name '___' is not defined` ab |
| **Zusatzaufgaben** | ohne Vorlage und ohne Code, nur Ziel und Doku-Links. Komplett in Eigenregie, für Schnelle |
| Wiederholung, Tipps & Ressourcen | Reflexionsfragen (Antwortkorridore für den Trainer in `antworten.md` bei den Musterlösungen) und Doku-Links |

Lücken je Lab: Lab 0: keine, nur ausführen und beobachten. Lab 1: zwei Schema-Typen, UPDATE-Bedingung, MERGE-Bedingung, Time-Travel-Option. Lab 2: drei Kafka-Metadatenspalten, Trigger 30 Sekunden, Feld `geraet` im Schema. Lab 3: Kennzahl ungültige Zeitstempel, `left_anti`, Broadcast-Hint, dazu drei Lücken in `lab3/bereinigung.py` und das Korrigieren der KI-Tests. Lab 4: Partitionsfilter, Zeilenfilter und Masken in `lab4/regeln.json`.

Die Teilnehmenden arbeiten direkt in den Notebooks unter `notebooks/`. Lab 2 startet den Event-Generator aus dem Notebook heraus im Hintergrund, ein zweites Terminal ist nicht nötig.

## Dateien

```
uebungen/
  demos/            Drehbuch und Code für die Demos am Grundlagentag
  notebooks/        Die Übungen: lab0_technik_check.ipynb ... lab4_trino_security.ipynb,
                    dazu einfuehrung_jupyter.ipynb (Bedienung von Jupyter, Screenshots in images/jupyter/)
  lab3/             bereinigung.py mit Spezifikation und drei Lücken, Ordner für eigene Tests
  lab4/             Vorlage für die Trino-Regeldatei
  ki/               Vorbereitete KI-Antworten für Lab 3 (Tests und Review, mit Fehlern)
```

## Musterlösungen und Aufholen

Die Musterlösungen liegen nicht in diesem Repo, sondern bei den Schulungsunterlagen (`loesungen/labN_loesung.ipynb`). Die Teilnehmenden bekommen sie nach der jeweiligen Übung als Notebook.

Jedes Lösungsnotebook ist das Übungsnotebook mit gefüllten Lücken, Lösungen zu den Beobachte-Fragen und ausgearbeiteten Zusatzaufgaben. Es braucht keine weiteren Dateien: Lab 3 schreibt Lösungsmodul und Tests nach `uebungen/lab3/loesung/`, Lab 4 die Regeldatei nach `uebungen/lab4/regeln_loesung.json`. Eigene Dateien der Teilnehmenden bleiben unverändert.

Aufholen: Lösungsnotebook von Lab n mit *Run All* ausführen, danach ist der Stand für Lab n+1 hergestellt. Voraussetzung ist der Stand nach Lab n-1. Die Lösungen sind idempotent.

## Entscheidungen

| Thema | Entscheidung |
|---|---|
| Superset (Lab 4, Demo D3) | Trino veröffentlicht Gold in die Workspace-Postgres (Katalog `postgres`), Superset nutzt die vom Template angelegte Verbindung. Die Trino-Regeln wirken in Superset nicht, deshalb nur Aggregate. Das ist Diskussionspunkt in Lab 4 |
| KI-Werkzeug (Lab 3) | Keine Zugänge beim Kunden. Vorbereitete KI-Antworten in `ki/`: Tests mit zwei falschen, einem wertlosen und einem schwachen Test, dazu ein Review mit drei abzulehnenden, einem heiklen und zwei brauchbaren Vorschlägen |
| Kafka ins Lakehouse (Lab 2) | Spark Structured Streaming, weil einfacher umzusetzen. Kafka Connect als Diskussion in Zusatzaufgabe Z3 |
| Aufholen | Lösungsnotebook der vorherigen Übung mit *Run All* ausführen |

## Ergänzungen der Umgebung für die Übungen

- Spark-Kafka-Connector, `pytest`, Korrekturdatei für das MERGE (`datengenerator/korrekturen.py`)
- Trino: dateibasierte Zugriffssteuerung (`scripts/trino-regeln.sh`), Katalog `postgres`
- Hilfsbibliothek `lib/lakehouse.py`, in jedem Notebook mit `from lakehouse import *`
- `scripts/zuruecksetzen.py` (auch Views und Checkpoints)

## Testergebnisse im Nachbau

| Lauf | Ergebnis |
|---|---|
| Lab 1 bis 4 einzeln, vollständig | grün |
| Korrigierte Tests gegen Musterlösung | 20 von 20 grün |
| KI-Tests gegen Musterlösung | 2 rot (die beiden absichtlich falschen), 6 grün |
| Demos D1 bis D3 | grün |
