#!/usr/bin/env bash
# Prueft alle Bausteine der Schulungsumgebung und zeigt eine Ampel.
#   scripts/pruefen.sh            schneller Check (ohne Spark)
#   scripts/pruefen.sh --spark    zusaetzlich Rauchtest Spark -> Delta -> Trino

set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$DIR/.venv/bin/python"
[ -f "$DIR/.state/s3.env" ] && { set -a; . "$DIR/.state/s3.env"; set +a; }

OK=0; NOK=0
check() {  # check <name> <befehl...>
  local name="$1"; shift
  if "$@" >/dev/null 2>&1; then printf '  [ OK ]  %s\n' "$name"; OK=$((OK + 1))
  else printf '  [FEHL]  %s\n' "$name"; NOK=$((NOK + 1)); fi
}
port() { (exec 3<>"/dev/tcp/localhost/$1") 2>/dev/null; }

echo "Schulungsumgebung Big Data (CEGOS)"
check "Java"                          java -version
check "Python-Umgebung (.venv)"       "$PY" -c "import pyspark, delta, pandas, deltalake, trino, kafka"
check "Object Storage (S3, :8333)"    "$PY" "$DIR/scripts/s3.py" ls lakehouse/roh
check "Rohdaten im Bucket"            bash -c "'$PY' '$DIR/scripts/s3.py' ls lakehouse/roh | grep -q transaktionen.csv"
# Schreiben getrennt pruefen: Hat SeaweedFS keine freien Volumes mehr, geht
# Lesen weiter, Schreiben haengt aber (siehe /tmp/seaweedfs.log)
check "Object Storage beschreibbar"   timeout 20 "$PY" -c "
from lakehouse import s3_dateisystem
fs = s3_dateisystem()
with fs.open_output_stream('lakehouse/_pruefen/probe.txt') as f: f.write(b'ok')
fs.delete_file('lakehouse/_pruefen/probe.txt')"
check "Datei-Browser (:8888)"         curl -sf -o /dev/null http://localhost:8888/
check "Hive Metastore (:9083)"        port 9083
check "Trino (:8085)"                 bash -c 'curl -sf http://localhost:8085/v1/info | grep -q "\"starting\":false"'
check "Kafka (:9092)"                 port 9092
check "Docker-Sidecar"                docker info
if [ "${1:-}" = "--spark" ]; then
  check "Rauchtest Spark/Delta/Trino" "$PY" "$DIR/scripts/rauchtest.py"
fi
echo
echo "$OK ok, $NOK fehlgeschlagen"
if [ "$NOK" -gt 0 ]; then
  echo "Tipp: ./init.sh erneut ausfuehren, Protokoll in ~/.bigdata-init.log"
  exit 1
fi
