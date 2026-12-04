#!/usr/bin/env bash
# Spielt eine Regeldatei fuer die Trino-Zugriffssteuerung ein (Lab 4).
# Trino liest sie innerhalb von 5 Sekunden neu, ein Neustart ist nicht noetig.
#
#   scripts/trino-regeln.sh uebungen/lab4/regeln.json
#   scripts/trino-regeln.sh --standard      alles erlauben (Ausgangszustand)

set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATEI="${1:?Regeldatei angeben, z. B. uebungen/lab4/regeln.json}"
[ "$DATEI" = "--standard" ] && DATEI="$DIR/docker/trino/regeln/regeln.json"

# Syntax vorab pruefen, sonst verweigert Trino jede Abfrage
python3 -m json.tool "$DATEI" >/dev/null || { echo "Keine gueltige JSON-Datei: $DATEI"; exit 1; }
docker cp "$DATEI" trino:/etc/trino/regeln/regeln.json
echo "Regeln eingespielt: $DATEI (aktiv nach spaetestens 5 Sekunden)"
