#!/usr/bin/env bash
# Baut den Coder-Workspace-Pod lokal nach und fuehrt init.sh darin aus.
#
#   test/nachbau.sh            aufbauen, init.sh ausfuehren
#   test/nachbau.sh neustart   Workspace-Neustart simulieren und init.sh erneut
#   test/nachbau.sh weg        alles entfernen
#
# Nachbau: ws-dind (Docker-Sidecar, privilegiert) und ws-dev (Workspace-Image)
# teilen sich den Netzwerk-Namespace wie Container im selben Pod. Die
# Workspace-Postgres laeuft als Container im Sidecar. Erwartet das Repo
# getted-started neben diesem Repo (fuer Kafka).

set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GETTED="${GETTED_STARTED:-$REPO/../getted-started}"
PG=(-e PGHOST=localhost -e PGUSERNAME=tester -e PGPASSWORD=PgGeheim123)

kopiere_repos() {
  tar -C "$REPO/.." --exclude=tpl --exclude=.venv --exclude=.state --exclude=daten/roh \
      --exclude=.git --exclude=.DS_Store -cf - "$(basename "$REPO")" 2>/dev/null \
    | docker exec -i ws-dev tar -xf - -C /home/coder/workspace 2>/dev/null
  docker exec ws-dev sudo chown -R coder:coder /home/coder/workspace
}

starte_kafka() {
  docker exec ws-dev bash -c 'cd ~/workspace/getted-started && docker compose -f kafka/docker-compose.yml up -d --quiet-pull'
}

init() { docker exec "${PG[@]}" ws-dev bash -c 'cd ~/workspace/big-data-cegos-environment && time ./init.sh'; }

case "${1:-auf}" in
  auf)
    docker rm -f ws-dev ws-dind >/dev/null 2>&1 || true
    docker run -d --privileged --name ws-dind -p 18085:8085 -p 18888:8888 \
      docker:dind dockerd -H tcp://127.0.0.1:2375 >/dev/null
    docker run -d --name ws-dev --network container:ws-dind \
      -e DOCKER_HOST=localhost:2375 codercom/enterprise-base:ubuntu sleep infinity >/dev/null
    # Template-Schritte nachstellen: Java 17 und psql
    docker exec ws-dev bash -c 'sudo apt-get -qq update >/dev/null && sudo apt-get -qqy install openjdk-17-jdk-headless postgresql-client >/dev/null 2>&1; mkdir -p ~/workspace'
    until docker exec ws-dev docker info >/dev/null 2>&1; do sleep 2; done
    docker exec ws-dev docker run -d --name ws-pg --network host -e POSTGRES_DB=default \
      -e POSTGRES_USER=tester -e POSTGRES_PASSWORD=PgGeheim123 postgres:16-alpine >/dev/null
    tar -C "$GETTED/.." --exclude=.git -cf - "$(basename "$GETTED")" 2>/dev/null \
      | docker exec -i ws-dev tar -xf - -C /home/coder/workspace 2>/dev/null
    kopiere_repos
    starte_kafka
    init
    echo "Trino-UI: http://localhost:18085   Datei-Browser: http://localhost:18888"
    ;;
  neustart)
    # Pod-Ende: Prozesse hart beendet, Sidecar ohne Images/Container.
    # Home-Volume und Workspace-Postgres (eigener Pod) bleiben.
    docker exec ws-dev pkill -9 -x weed || true
    docker exec ws-dev bash -c 'docker ps -aq --filter name=trino --filter name=hive-metastore --filter name=broker --filter name=kafka-ui | xargs -r docker rm -f >/dev/null; docker image prune -af >/dev/null; docker builder prune -af >/dev/null'
    kopiere_repos
    starte_kafka
    init
    ;;
  weg)
    docker rm -f ws-dev ws-dind
    ;;
  *)
    sed -n '2,8p' "$0"; exit 2 ;;
esac
