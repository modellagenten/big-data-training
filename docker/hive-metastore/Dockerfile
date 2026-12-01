# Hive Metastore mit PostgreSQL-Backend (die Workspace-Postgres des Templates,
# eigene PVC). So ueberlebt der Katalog Workspace-Neustarts, obwohl der
# Docker-Sidecar keinen persistenten Speicher hat.
FROM apache/hive:4.1.0
ADD --chown=hive:hive https://repo1.maven.org/maven2/org/postgresql/postgresql/42.7.4/postgresql-42.7.4.jar /opt/hive/lib/postgresql-42.7.4.jar
# S3-Treiber (im Image vorhanden, aber nicht im Klassenpfad des Metastores)
USER root
RUN cp /opt/hadoop/share/hadoop/tools/lib/hadoop-aws-3.4.1.jar \
       /opt/hadoop/share/hadoop/tools/lib/bundle-2.24.6.jar /opt/hive/lib/
USER hive
COPY --chown=hive:hive core-site.xml /opt/hive/conf/core-site.xml
