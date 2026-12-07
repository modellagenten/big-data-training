# Schulungsumgebung Big Data (CEGOS)

Lakehouse-Umgebung für die Schulung "Big Data Grundlagen und Vertiefung". Sie läuft im Coder-Workspace des Seminaranbieters und ergänzt das Basis-Template um Delta Lake, Trino und einen Katalog.

Die Übungen und Demos stehen in [uebungen/](uebungen/README.md). Die Musterlösungen liegen nicht hier, die Teilnehmenden bekommen sie nach der Übung als Notebook.

## Einbinden in den Workspace

Das Coder-Template klont alle Repos aus dem Parameter **Git Repositories** nach `~/workspace/` und führt eine `init.sh` im Repo-Root bei jedem Workspace-Start aus. Dieses Repo dort eintragen (zusätzlich zu `getted-started`, das Kafka liefert).

Beim Anlegen des Workspace wählen:

| Parameter | Empfehlung | Grund |
|---|---|---|
| Memory | **8 GB** oder mehr | Spark-Driver (2 GB), Airflow, Jupyter und code-server teilen sich das Limit des Workspace-Containers |
| CPU | 6 Cores (Standard) | Spark läuft mit `local[4]` |
| Home disk size | **20 GB** | Diese Umgebung belegt ca. 4 GB, dazu kommen Airflow, Jupyter und `getted-started`. Nachträglich nicht änderbar |

Startzeit im lokalen Test: ca. 2,5 Minuten beim ersten Start (Pakete, Jars, Images), ca. 3 Minuten nach einem Workspace-Neustart, weil der Docker-Sidecar seine Images dabei verliert und sie neu zieht. Im Netz des Anbieters kann es länger dauern. Erneutes `./init.sh` bei laufendem Workspace: ca. 40 Sekunden.

## Was läuft wo

| Dienst | Version | Läuft als | Port | Zustand |
|---|---|---|---|---|
| Object Storage (SeaweedFS, S3) | 4.48 | Prozess im Workspace | 8333 (S3), 8888 (Datei-Browser) | `.state/seaweedfs` im Home-Volume |
| Hive Metastore (Katalog) | 4.1.0 | Docker-Sidecar | 9083 | Datenbank `metastore` in der Workspace-Postgres |
| Trino (Kataloge `delta`, `postgres`) | 484 | Docker-Sidecar | 8085 (Web-UI) | keiner |
| Spark (lokal) mit Delta Lake | 4.1.1 / 4.3.1 | Python-venv im Workspace | 4040 (Spark-UI) | `~/.ivy2*` (Jars) |
| Pandas, delta-rs | 2.3.3 / 1.6.6 | Python-venv | – | – |
| Kafka mit UI | aus `getted-started` | Docker-Sidecar | 9092, 8088 | keiner (Topics gehen beim Neustart verloren) |

## Oberflächen im Browser öffnen

Im Workspace hilft `localhost` im Browser nicht. Die Oberflächen sind über den Coder-Proxy erreichbar, entweder im Coder-Dashboard über "Ports" oder direkt nach diesem Muster:

```
https://<port>--main--<workspace>--<benutzer>.coder.prod-cegos.tiq-solutions.de<pfad>
```

| Oberfläche | Port | Pfad |
|---|---|---|
| Trino-Web-UI | 8085 | `/ui/` (Login nur mit Benutzername) |
| Datei-Browser (Object Storage) | **8888** | `/buckets/lakehouse/` |
| Kafka UI | **8088** | `/` |
| Spark-UI | 4040 | `/` (nur solange eine Spark-Session läuft) |

Achtung, 8888 und 8088 sind leicht zu verwechseln. Wer den Pfad `/buckets/...` auf Port 8088 öffnet, bekommt von Kafka UI einen JSON-Fehler `404 NOT_FOUND`.

Daten liegen im Bucket `lakehouse`:

```
s3://lakehouse/
  roh/           CSV-Rohdaten (kunden, konten, haendler, transaktionen, korrekturen)
  bronze/        Lab 1 und 2
  silver/        Lab 3
  gold/          Lab 4
  demo/          Demos am Grundlagentag
  _checkpoints/  Streaming-Checkpoints (Lab 2)
```

Trino-Katalog `delta` mit den Schemas `bronze`, `silver`, `gold`. Spark schreibt Delta pfadbasiert (`s3a://lakehouse/...`), Trino registriert die Tabellen im Metastore. Der Katalog `postgres` zeigt auf die Workspace-Postgres. Darüber wird Gold für das geteilte Superset veröffentlicht, das nur diese Postgres erreicht.

Trino nutzt eine dateibasierte Zugriffssteuerung. Im Ausgangszustand darf jeder alles. Lab 4 spielt Regeln für die Testnutzer `anna` und `ben` ein (`scripts/trino-regeln.sh`).

## Arbeiten

- **Jupyter:** Kernel "Python (Big Data CEGOS)" wählen, dann `from lakehouse import *` und `spark = spark_session()`. Spark ist für Delta, S3 und Kafka konfiguriert. Die Hilfsfunktionen stehen in `lib/lakehouse.py`.
- **Trino:** `scripts/trino.sh` (CLI, `--user anna` für einen anderen Benutzer) oder Web-UI auf Port 8085.
- **Events für Lab 2:** `.venv/bin/python datengenerator/eventgen.py`.

## Hilfsskripte

| Skript | Zweck |
|---|---|
| `init.sh` | Baut alles auf, idempotent. Protokoll: `~/.bigdata-init.log` |
| `scripts/pruefen.sh [--spark]` | Ampel über alle Bausteine |
| `scripts/zuruecksetzen.py [schema ...]` | Lab-Tabellen und Views abmelden, Dateien und Checkpoints löschen, Rohdaten bleiben |
| `scripts/trino-regeln.sh <datei>` | Regeldatei für die Trino-Zugriffssteuerung einspielen (`--standard`: alles erlauben) |
| `scripts/s3.py ls lakehouse/roh` | Bucket-Inhalt ansehen (ohne mc/aws-CLI) |
| `datengenerator/generate.py` | Synthetische Zahlungsverkehrsdaten, deterministisch (`--seed`) |
| `datengenerator/korrekturen.py` | Nachlieferung für das MERGE in Lab 1 |
| `scripts/teilnehmer-anlegen.sh <liste.csv>` | Coder-Benutzer (gleiches Passwort) und Workspaces anlegen, läuft lokal mit `coder login` als Owner. Parameter in `scripts/coder-parameter.yaml`, Format der Liste in `scripts/teilnehmer.beispiel.csv`. Workspaces heißen `bigdata-<benutzer>`. `--loeschen` entfernt sie |


## Lokal testen

`test/nachbau.sh` baut den Workspace-Pod mit Docker nach: ein Dev-Container (`codercom/enterprise-base:ubuntu`) im Netzwerk-Namespace eines `docker:dind`-Containers, dazu Java, eine Postgres und Kafka aus `getted-started`. Dann läuft `init.sh` darin. Geprüft sind Erststart, Warmstart und Neustart mit leerem Sidecar, die Daten bleiben dabei erhalten.

```bash
test/nachbau.sh            # aufbauen und init.sh ausführen
test/nachbau.sh neustart   # Workspace-Neustart simulieren (Sidecar leeren) und init.sh erneut
test/nachbau.sh weg        # aufräumen
```
