# Schulungsumgebung Big Data (CEGOS)

Lakehouse-Umgebung für die Schulung "Big Data Grundlagen und Vertiefung". Sie läuft im Coder-Workspace des Seminaranbieters und ergänzt das Basis-Template um Delta Lake, Trino und einen Katalog.

Die Übungen, Demos und Lösungen stehen in [uebungen/](uebungen/README.md).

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

Die Ports sind im Coder-Dashboard über "Ports" erreichbar.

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
| `scripts/aufholen.py <lab>` | Stand vor Lab n aus den Musterlösungen herstellen |
| `scripts/trino-regeln.sh <datei>` | Regeldatei für die Trino-Zugriffssteuerung einspielen (`--standard`: alles erlauben) |
| `scripts/s3.py ls lakehouse/roh` | Bucket-Inhalt ansehen (ohne mc/aws-CLI) |
| `datengenerator/generate.py` | Synthetische Zahlungsverkehrsdaten, deterministisch (`--seed`) |
| `datengenerator/korrekturen.py` | Nachlieferung für das MERGE in Lab 1 |

## Entscheidungen und Hintergründe

- **Eigener Object Storage statt MinIO aus dem Template.** Die MinIO-Community-Downloads, die das Template nutzt, liefern HTTP 410 (Stand 05.11.2026). Auch das Docker-Hub-Repository `minio/minio` ist leer.
- **Hive Metastore trotz "Hive raus" im Schulungsinhalt.** Der Trino-Delta-Connector unterstützt laut Doku nur `thrift` oder `glue` als Metastore. Er ist reine Infrastruktur und kein Schulungsthema.
- **Keine Bind-Mounts, kein Zustand im Sidecar.** Der Docker-Daemon läuft im Sidecar ohne Zugriff auf das Home-Volume und ohne persistenten Speicher. Konfiguration ist deshalb in die Images eingebaut (`docker/`), Zugangsdaten kommen als Umgebungsvariablen.
- **Trino verarbeitet Forwarded-Header.** Die Ports sind im Workspace nur über den Coder-Proxy erreichbar (`https://8085--main--<workspace>--<user>.<domain>`). Der Proxy setzt `X-Forwarded-*`-Header, und Trino lehnt solche Anfragen ohne `http-server.process-forwarded=true` mit HTTP 406 ab. Im lokalen Nachbau fällt das nicht auf, weil dort kein Proxy davor sitzt.
- **Python 3.12 über uv.** Das Template-Image (`enterprise-base:ubuntu`, immer `latest`) bringt derzeit Python 3.14 mit, dafür fehlen pyarrow-Wheels.
- **Versionen gepinnt.** Delta 4.3.x passt laut Delta-Kompatibilitätstabelle zu Spark 4.0/4.1, `delta-spark 4.3.1` verlangt `pyspark<=4.1.1`.
- **`PYSPARK_PYTHON` im venv gesetzt.** Ohne diese Variable startet Spark seine Python-Worker mit dem System-Python 3.14 und bricht mit `PYTHON_VERSION_MISMATCH` ab, sobald Python-Code in den Tasks läuft (lokale DataFrames, UDFs). `init.sh` setzt sie über eine `.pth`-Datei im venv.
- **SeaweedFS mit 1-GB-Volumes und fester Obergrenze.** Mit den Standardwerten (30 GB je Volume, Anzahl aus freiem Platz) hat SeaweedFS auf einer kleinen Home-Disk nur wenige Volumes. Sind sie belegt, hängen alle Schreibzugriffe ohne Fehlermeldung beim Client ("No writable volumes" in `/tmp/seaweedfs.log`). Ändern sich die Startparameter, startet `init.sh` SeaweedFS neu.

## Lokal testen

`test/nachbau.sh` baut den Workspace-Pod mit Docker nach: ein Dev-Container (`codercom/enterprise-base:ubuntu`) im Netzwerk-Namespace eines `docker:dind`-Containers, dazu Java, eine Postgres und Kafka aus `getted-started`. Dann läuft `init.sh` darin. Geprüft sind Erststart, Warmstart und Neustart mit leerem Sidecar, die Daten bleiben dabei erhalten.

```bash
test/nachbau.sh            # aufbauen und init.sh ausführen
test/nachbau.sh neustart   # Workspace-Neustart simulieren (Sidecar leeren) und init.sh erneut
test/nachbau.sh weg        # aufräumen
```
