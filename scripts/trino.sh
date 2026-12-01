#!/usr/bin/env bash
# Trino-CLI im Trino-Container. Beispiele:
#   scripts/trino.sh                                   interaktiv
#   scripts/trino.sh --execute "SHOW SCHEMAS FROM delta"
#   scripts/trino.sh --user anna                       als anderer Benutzer (Lab 4)
exec docker exec -it trino trino --catalog delta "$@"
