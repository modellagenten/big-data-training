#!/usr/bin/env bash
# Initialisiert die Lakehouse-Umgebung im Coder-Workspace.
#
# Wird vom Coder-Template (coder_script "git_repos") bei jedem Workspace-Start
# automatisch ausgefuehrt. Das Skript ist idempotent: Was schon da ist, wird
# uebersprungen. Manuell erneut starten: ./init.sh
#
# Was es aufbaut (Details: README.md):
#   - Python 3.12 + PySpark/Delta/Pandas in .venv, Jupyter-Kernel
#   - Object Storage SeaweedFS (S3, im Workspace, Daten im Home-Volume)
#   - Hive Metastore + Trino (Docker-Sidecar), Katalog in der Workspace-Postgres
#   - Schulungsdaten im Bucket "lakehouse"
#
# Voraussetzungen aus dem Coder-Template:
#   - Docker-in-Docker-Sidecar (DOCKER_HOST)
#   - Workspace-Postgres (PGHOST, PGUSERNAME, PGPASSWORD) und psql
#   - Java 17 (installiert das Template per apt beim Start)
#   - Kafka aus dem Repo getted-started (localhost:9092)
#
# Protokoll: ~/.bigdata-init.log

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG="${HOME}/.bigdata-init.log"
STATE="${SCRIPT_DIR}/.state"
VENV="${SCRIPT_DIR}/.venv"
BUCKET="lakehouse"

# Gepinnte Versionen
PYTHON_VERSION="3.12"
UV_VERSION="0.13.2"
SEAWEEDFS_VERSION="4.48"
DELTA_VERSION="4.3.1"     # muss zu delta-spark in requirements.txt passen

exec > >(tee -a "$LOG") 2>&1
echo "=== big-data-cegos init: $(date -Iseconds) ==="

FEHLER=0
schritt() { echo; echo "--- $* ---"; }
warnung() { echo "WARNUNG: $*"; FEHLER=$((FEHLER + 1)); }

warte_auf() {  # warte_auf <beschreibung> <sekunden> <befehl...>
  local was="$1" max="$2"; shift 2
  local t=0
  until "$@" >/dev/null 2>&1; do
    if [ "$t" -ge "$max" ]; then return 1; fi
    sleep 3; t=$((t + 3))
  done
  echo "$was bereit (${t}s)"
}

case "$(uname -m)" in
  x86_64) ARCH=amd64 ;;
  aarch64|arm64) ARCH=arm64 ;;
  *) ARCH="$(uname -m)" ;;
esac

mkdir -p "$STATE/bin" "$STATE/seaweedfs/data"
export PATH="$STATE/bin:$PATH"

# ─── 0. Zugangsdaten Object Storage ─────────────────────────────────────
# Einmal pro Workspace erzeugt, persistent im Home-Volume.
if [ ! -f "$STATE/s3.env" ]; then
  cat > "$STATE/s3.env" <<EOF
S3_ENDPOINT=http://localhost:8333
S3_ACCESS_KEY=lakehouse
S3_SECRET_KEY=$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)
EOF
  chmod 600 "$STATE/s3.env"
fi
set -a; . "$STATE/s3.env"; set +a

# ─── 1. Python-Umgebung ─────────────────────────────────────────────────
# Python wird gepinnt, weil das Template-Image (enterprise-base:latest) seine
# Python-Version jederzeit aendern kann (Stand 11/2026: 3.14, dafuer fehlen
# pyarrow-Wheels).
schritt "1. Python ${PYTHON_VERSION} und Pakete (${VENV})"
if [ "$(uv --version 2>/dev/null | cut -d' ' -f2)" != "$UV_VERSION" ]; then
  curl -LsSf "https://astral.sh/uv/${UV_VERSION}/install.sh" \
    | env UV_INSTALL_DIR="$STATE/bin" UV_NO_MODIFY_PATH=1 sh >/dev/null \
    || warnung "uv-Installation fehlgeschlagen"
fi
[ -x "$VENV/bin/python" ] || uv venv --quiet --python "$PYTHON_VERSION" "$VENV" || warnung "venv fehlgeschlagen"
REQ_HASH="$(sha256sum "$SCRIPT_DIR/requirements.txt" | cut -c1-16)"
if [ "$(cat "$STATE/requirements.hash" 2>/dev/null)" != "$REQ_HASH" ]; then
  if uv pip install --quiet --python "$VENV/bin/python" -r "$SCRIPT_DIR/requirements.txt"; then
    echo "$REQ_HASH" > "$STATE/requirements.hash"
    echo "Pakete installiert"
  else
    warnung "Paketinstallation fehlgeschlagen"
  fi
else
  echo "Pakete aktuell"
fi
"$VENV/bin/python" -m ipykernel install --user --name bigdata-cegos \
  --display-name "Python (Big Data CEGOS)" >/dev/null 2>&1 \
  && echo "Jupyter-Kernel 'Python (Big Data CEGOS)' registriert" \
  || warnung "Jupyter-Kernel nicht registriert"
# Hilfsbibliothek lib/lakehouse.py in jedem Notebook importierbar machen
# und Spark-Python-Worker auf dasselbe Python festlegen (sonst nimmt Spark das
# System-Python des Images, Fehler PYTHON_VERSION_MISMATCH). Zeilen mit
# "import" in einer .pth-Datei fuehrt Python bei jedem Start aus.
SITE="$("$VENV/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
cat > "$SITE/bigdata-cegos.pth" <<EOF
$SCRIPT_DIR/lib
import os, sys; os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
EOF

# ─── 2. Spark-Konfiguration ─────────────────────────────────────────────
schritt "2. Spark-Konfiguration"
SPARK_HOME="$("$VENV/bin/python" -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))' 2>/dev/null)"
if [ -n "$SPARK_HOME" ]; then
  # hadoop-aws muss exakt zur mit pyspark ausgelieferten Hadoop-Version passen
  HADOOP_VERSION="$(ls "$SPARK_HOME"/jars/hadoop-client-api-*.jar | sed -E 's/.*hadoop-client-api-(.*)\.jar/\1/')"
  SPARK_VERSION="$("$VENV/bin/python" -c 'import pyspark; print(pyspark.__version__)')"
  mkdir -p "$SPARK_HOME/conf"
  sed -e "s|__DELTA_VERSION__|${DELTA_VERSION}|" \
      -e "s|__SPARK_VERSION__|${SPARK_VERSION}|" \
      -e "s|__PYTHON__|${VENV}/bin/python|" \
      -e "s|__HADOOP_VERSION__|${HADOOP_VERSION}|" \
      -e "s|__S3_ENDPOINT__|${S3_ENDPOINT}|" \
      -e "s|__S3_ACCESS_KEY__|${S3_ACCESS_KEY}|" \
      -e "s|__S3_SECRET_KEY__|${S3_SECRET_KEY}|" \
      "$SCRIPT_DIR/spark/spark-defaults.conf.tpl" > "$SPARK_HOME/conf/spark-defaults.conf"
  echo "spark-defaults.conf geschrieben (Delta ${DELTA_VERSION}, Hadoop ${HADOOP_VERSION})"
else
  warnung "pyspark nicht installiert"
fi
command -v java >/dev/null || warte_auf "Java" 300 command -v java || warnung "java nicht gefunden, Spark startet nicht"

# ─── 3. Object Storage (SeaweedFS) ──────────────────────────────────────
schritt "3. Object Storage (SeaweedFS ${SEAWEEDFS_VERSION})"
if [ "$(cat "$STATE/bin/weed.version" 2>/dev/null)" != "$SEAWEEDFS_VERSION" ]; then
  curl -fsSL "https://github.com/seaweedfs/seaweedfs/releases/download/${SEAWEEDFS_VERSION}/linux_${ARCH}.tar.gz" \
    | tar -xz -C "$STATE/bin" weed \
    && echo "$SEAWEEDFS_VERSION" > "$STATE/bin/weed.version" \
    || warnung "Download SeaweedFS fehlgeschlagen"
fi
cat > "$STATE/seaweedfs/s3.json" <<EOF
{"identities": [{"name": "lakehouse",
  "credentials": [{"accessKey": "${S3_ACCESS_KEY}", "secretKey": "${S3_SECRET_KEY}"}],
  "actions": ["Admin", "Read", "List", "Tagging", "Write"]}]}
EOF
# Ports: 8333 S3, 8888 Filer-UI (Datei-Browser), 9333 Master, 8089 Volume
# (8080 ist durch Airflow belegt).
# Volumes: 1 GB statt 30 GB Standard und feste Obergrenze. Mit den Standards
# leitet SeaweedFS die Zahl der Volumes aus freiem Platz / 30 GB ab, das sind
# auf einer kleinen Home-Disk nur wenige. Sind sie belegt, haengen alle
# Schreibzugriffe ("No writable volumes"). Volumes belegen nur so viel Platz
# wie ihre Daten.
WEED_ARGS="-dir=$STATE/seaweedfs/data -ip=127.0.0.1 -ip.bind=0.0.0.0 \
-master.port=9333 -master.volumeSizeLimitMB=1024 \
-volume.port=8089 -volume.max=200 \
-filer -filer.port=8888 \
-s3 -s3.port=8333 -s3.config=$STATE/seaweedfs/s3.json"
starte_seaweedfs() {
  # shellcheck disable=SC2086
  nohup weed server $WEED_ARGS > /tmp/seaweedfs.log 2>&1 &
  echo "$WEED_ARGS" > "$STATE/seaweedfs/args"
}
s3_ok() { "$VENV/bin/python" "$SCRIPT_DIR/scripts/s3.py" bucket "$BUCKET"; }
# Nicht auf pgrep verlassen: ein halb beendeter oder Zombie-Prozess wuerde als
# "laeuft" zaehlen. Massgeblich ist, ob S3 antwortet und die Parameter passen.
if s3_ok >/dev/null 2>&1 && [ "$(cat "$STATE/seaweedfs/args" 2>/dev/null)" = "$WEED_ARGS" ]; then
  echo "Object Storage laeuft bereits"
else
  pkill -9 -x weed 2>/dev/null; sleep 1
  starte_seaweedfs
  warte_auf "Object Storage" 120 s3_ok || warnung "Object Storage nicht erreichbar (Log: /tmp/seaweedfs.log)"
fi

# ─── 4. Schulungsdaten ──────────────────────────────────────────────────
schritt "4. Schulungsdaten"
ROH="$SCRIPT_DIR/daten/roh"
if [ ! -f "$ROH/_meta.json" ]; then
  "$VENV/bin/python" "$SCRIPT_DIR/datengenerator/generate.py" --out "$ROH" || warnung "Datengenerator fehlgeschlagen"
else
  echo "Rohdaten vorhanden: $(tr -d '\n ' < "$ROH/_meta.json")"
fi
if [ ! -f "$ROH/korrekturen.csv" ]; then
  "$VENV/bin/python" "$SCRIPT_DIR/datengenerator/korrekturen.py" --roh "$ROH" || warnung "Korrekturdatei fehlgeschlagen"
fi
# laedt nur fehlende oder geaenderte Dateien hoch
"$VENV/bin/python" "$SCRIPT_DIR/scripts/s3.py" upload "$ROH" "${BUCKET}/roh" \
  || warnung "Upload der Rohdaten fehlgeschlagen"

# ─── 5. Hive Metastore und Trino (Docker) ───────────────────────────────
schritt "5. Hive Metastore und Trino (Docker-Sidecar)"
export PGHOST="${PGHOST:-}" PGUSERNAME="${PGUSERNAME:-}" PGPASSWORD="${PGPASSWORD:-}"
HMS_IS_RESUME=false
if [ -z "$PGHOST" ]; then
  warnung "PGHOST nicht gesetzt (laeuft das Skript im Coder-Workspace?)"
elif warte_auf "Postgres" 180 psql -h "$PGHOST" -U "$PGUSERNAME" -d default -tAc "select 1"; then
  psql -h "$PGHOST" -U "$PGUSERNAME" -d default -tAc "select 1 from pg_database where datname='metastore'" | grep -q 1 \
    || psql -h "$PGHOST" -U "$PGUSERNAME" -d default -qc "create database metastore" \
    || warnung "Datenbank metastore konnte nicht angelegt werden"
  # Schema schon vorhanden? Dann nicht neu initialisieren.
  psql -h "$PGHOST" -U "$PGUSERNAME" -d metastore -tAc \
    "select 1 from information_schema.tables where table_name='VERSION'" | grep -q 1 && HMS_IS_RESUME=true
else
  warnung "Postgres ${PGHOST} nicht erreichbar"
fi
export HMS_IS_RESUME
echo "Metastore-Schema vorhanden: ${HMS_IS_RESUME}"

if warte_auf "Docker" 180 docker info; then
  # Der Sidecar verliert Images bei jedem Workspace-Neustart, daher wird hier
  # bei jedem Start gebaut (Basis-Images werden aus Docker Hub gezogen).
  docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d --build --quiet-pull \
    || warnung "docker compose up fehlgeschlagen"
  warte_auf "Trino" 300 bash -c 'curl -sf http://localhost:8085/v1/info | grep -q "\"starting\":false"' \
    || warnung "Trino nicht erreichbar (docker logs trino)"
else
  warnung "Docker nicht erreichbar (DOCKER_HOST=${DOCKER_HOST:-})"
fi

# ─── 6. Kafka (aus getted-started) ──────────────────────────────────────
schritt "6. Kafka"
warte_auf "Kafka" 180 bash -c 'exec 3<>/dev/tcp/localhost/9092' \
  || warnung "Kafka nicht erreichbar unter localhost:9092 (startet das Repo getted-started)"

# ─── 7. Rauchtest und Vorwaermen ────────────────────────────────────────
schritt "7. Rauchtest (Spark -> Delta -> Trino)"
# Laedt beim ersten Mal die Delta- und S3A-Jars nach ~/.ivy2 (persistent)
"$VENV/bin/python" "$SCRIPT_DIR/scripts/rauchtest.py" || warnung "Rauchtest fehlgeschlagen"

echo
if [ "$FEHLER" -eq 0 ]; then
  echo "=== Umgebung bereit ==="
else
  echo "=== Umgebung mit ${FEHLER} Warnung(en) gestartet, Details in ${LOG} ==="
fi
echo "Trino-UI:      http://localhost:8085"
echo "Datei-Browser: http://localhost:8888/buckets/${BUCKET}/"
exit 0
