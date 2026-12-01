# Schulungsumgebung Big Data (CEGOS)

Lakehouse-Umgebung für die Schulung "Big Data Grundlagen und Vertiefung". Sie läuft im Coder-Workspace des Seminaranbieters und ergänzt das Basis-Template um Delta Lake, Trino und einen Katalog.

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
| Trino | 484 | Docker-Sidecar | 8085 (Web-UI) | keiner |
| Spark (lokal) mit Delta Lake | 4.1.1 / 4.3.1 | Python-venv im Workspace | 4040 (Spark-UI) | `~/.ivy2*` (Jars) |
| Pandas, delta-rs | 2.3.3 / 1.6.6 | Python-venv | – | – |
| Kafka mit UI | aus `getted-started` | Docker-Sidecar | 9092, 8088 | keiner (Topics gehen beim Neustart verloren) |

Die Ports sind im Coder-Dashboard über "Ports" erreichbar.

Daten liegen im Bucket `lakehouse`:

```
s3://lakehouse/
  roh/      CSV-Rohdaten (kunden, konten, haendler, transaktionen)
  bronze/   Lab 1 und 2
  silver/   Lab 3
  gold/     Lab 4
```

Trino-Katalog: `delta`, Schemas `bronze`, `silver`, `gold`. Spark schreibt Delta pfadbasiert (`s3a://lakehouse/...`), Trino registriert die Tabellen im Metastore.

## Arbeiten

- **Jupyter:** Kernel "Python (Big Data CEGOS)" wählen. `SparkSession.builder.getOrCreate()` ist bereits für Delta und S3 konfiguriert.
- **Trino:** `scripts/trino.sh` (CLI) oder Web-UI auf Port 8085.
- **Events für Lab 2:** `.venv/bin/python datengenerator/eventgen.py`.

## Hilfsskripte

| Skript | Zweck |
|---|---|
| `init.sh` | Baut alles auf, idempotent. Protokoll: `~/.bigdata-init.log` |
| `scripts/pruefen.sh [--spark]` | Ampel über alle Bausteine |
| `scripts/zuruecksetzen.py [schema ...]` | Lab-Tabellen abmelden und Dateien löschen, Rohdaten bleiben |
| `scripts/s3.py ls lakehouse/roh` | Bucket-Inhalt ansehen (ohne mc/aws-CLI) |
| `datengenerator/generate.py` | Synthetische Zahlungsverkehrsdaten, deterministisch (`--seed`) |

## Entscheidungen und Hintergründe

- **Eigener Object Storage statt MinIO aus dem Template.** Die MinIO-Community-Downloads, die das Template nutzt, liefern HTTP 410 (Stand 05.11.2026). Auch das Docker-Hub-Repository `minio/minio` ist leer.
- **Hive Metastore trotz "Hive raus" im Schulungsinhalt.** Der Trino-Delta-Connector unterstützt laut Doku nur `thrift` oder `glue` als Metastore. Er ist reine Infrastruktur und kein Schulungsthema.
- **Keine Bind-Mounts, kein Zustand im Sidecar.** Der Docker-Daemon läuft im Sidecar ohne Zugriff auf das Home-Volume und ohne persistenten Speicher. Konfiguration ist deshalb in die Images eingebaut (`docker/`), Zugangsdaten kommen als Umgebungsvariablen.
- **Python 3.12 über uv.** Das Template-Image (`enterprise-base:ubuntu`, immer `latest`) bringt derzeit Python 3.14 mit, dafür fehlen pyarrow-Wheels.
- **Versionen gepinnt.** Delta 4.3.x passt laut Delta-Kompatibilitätstabelle zu Spark 4.0/4.1, `delta-spark 4.3.1` verlangt `pyspark<=4.1.1`.

## Lokal testen

`test/nachbau.sh` baut den Workspace-Pod mit Docker nach: ein Dev-Container (`codercom/enterprise-base:ubuntu`) im Netzwerk-Namespace eines `docker:dind`-Containers, dazu Java, eine Postgres und Kafka aus `getted-started`. Dann läuft `init.sh` darin. Geprüft sind Erststart, Warmstart und Neustart mit leerem Sidecar, die Daten bleiben dabei erhalten.

```bash
test/nachbau.sh            # aufbauen und init.sh ausführen
test/nachbau.sh neustart   # Workspace-Neustart simulieren (Sidecar leeren) und init.sh erneut
test/nachbau.sh weg        # aufräumen
```
