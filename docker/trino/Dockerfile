# Trino mit eingebauter Konfiguration. Bind-Mounts gehen im Coder-Workspace
# nicht, weil der Docker-Daemon im Sidecar das Home-Verzeichnis nicht sieht.
FROM trinodb/trino:484
COPY --chown=trino:trino etc/ /etc/trino/
