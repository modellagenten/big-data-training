# Trino mit eingebauter Konfiguration. Bind-Mounts gehen im Coder-Workspace
# nicht, weil der Docker-Daemon im Sidecar das Home-Verzeichnis nicht sieht.
FROM trinodb/trino:484
COPY --chown=trino:trino etc/ /etc/trino/
# Standardregeln (alles erlaubt). Lab 4 tauscht sie zur Laufzeit aus
# (scripts/trino-regeln.sh), Trino liest sie alle 5 Sekunden neu.
COPY --chown=trino:trino regeln/ /etc/trino/regeln/
