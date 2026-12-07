"""Hilfsfunktionen fuer die Uebungen der Schulung Big Data (CEGOS).

Im Notebook (Kernel "Python (Big Data CEGOS)"):

    from lakehouse import *
    spark = spark_session()
    trino("SELECT 1")

Pfade: Spark schreibt mit s3a://, Trino und delta-rs erwarten s3://. Die
Funktionen hier nehmen beide Schreibweisen an.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

BUCKET = "lakehouse"
ROH = f"s3a://{BUCKET}/roh"
BRONZE = f"s3a://{BUCKET}/bronze"
SILVER = f"s3a://{BUCKET}/silver"
GOLD = f"s3a://{BUCKET}/gold"
CHECKPOINTS = f"s3a://{BUCKET}/_checkpoints"

KAFKA = "localhost:9092"
TRINO_HOST, TRINO_PORT = "localhost", 8085

REPO = Path(__file__).resolve().parent.parent

__all__ = [
    "BUCKET", "ROH", "BRONZE", "SILVER", "GOLD", "CHECKPOINTS", "KAFKA", "REPO",
    "spark_session", "trino", "registrieren", "dateien", "dateistatistik",
    "delta_log", "commit", "storage_options", "s3a", "s3", "s3_dateisystem",
]


# ─── Pfade ──────────────────────────────────────────────────────────────

def s3a(pfad: str) -> str:
    """Pfad in Spark-Schreibweise (s3a://...)."""
    return "s3a://" + _ohne_schema(pfad)


def s3(pfad: str) -> str:
    """Pfad in Trino-/delta-rs-Schreibweise (s3://...)."""
    return "s3://" + _ohne_schema(pfad)


def _ohne_schema(pfad: str) -> str:
    for p in ("s3a://", "s3://"):
        if pfad.startswith(p):
            return pfad[len(p):].rstrip("/")
    return pfad.rstrip("/")


# ─── Zugangsdaten Object Storage ────────────────────────────────────────

def _zugang() -> dict:
    datei = REPO / ".state" / "s3.env"
    werte = {}
    if datei.exists():
        for zeile in datei.read_text().splitlines():
            if "=" in zeile:
                k, v = zeile.split("=", 1)
                werte[k.strip()] = v.strip()
    for k in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY"):
        if k in os.environ:
            werte[k] = os.environ[k]
    werte.setdefault("S3_ENDPOINT", "http://localhost:8333")
    return werte


def s3_dateisystem():
    """pyarrow-Dateisystem auf den Object Storage."""
    from pyarrow import fs
    z = _zugang()
    schema, host = z["S3_ENDPOINT"].split("://", 1)
    return fs.S3FileSystem(
        access_key=z["S3_ACCESS_KEY"], secret_key=z["S3_SECRET_KEY"],
        endpoint_override=host, scheme=schema, region="us-east-1",
        allow_bucket_creation=True, allow_bucket_deletion=True,
    )


def storage_options() -> dict:
    """Zugangsdaten fuer delta-rs (Paket deltalake), z. B.
    write_deltalake(s3(BRONZE + "/kunden"), df, storage_options=storage_options())"""
    z = _zugang()
    return {
        "AWS_ENDPOINT_URL": z["S3_ENDPOINT"],
        "AWS_ACCESS_KEY_ID": z["S3_ACCESS_KEY"],
        "AWS_SECRET_ACCESS_KEY": z["S3_SECRET_KEY"],
        "AWS_REGION": "us-east-1",
        "AWS_ALLOW_HTTP": "true",
        # Kein Lock-Dienst im Workspace; nur ein Schreiber je Tabelle
        "AWS_S3_ALLOW_UNSAFE_RENAME": "true",
    }


# ─── Spark ──────────────────────────────────────────────────────────────

def spark_session(name: str = "uebung"):
    """SparkSession mit Delta und S3 (Konfiguration aus spark-defaults.conf).
    Spark-UI: Port 4040 (Coder-Dashboard -> Ports)."""
    from pyspark.sql import SparkSession
    spark = SparkSession.builder.appName(name).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


# ─── Trino ──────────────────────────────────────────────────────────────

def trino(sql: str, user: str = "kurs", catalog: str = "delta"):
    """Fuehrt eine SQL-Anweisung in Trino aus und gibt das Ergebnis als
    pandas-DataFrame zurueck. user: Trino-Benutzer (Lab 4: anna, ben, admin)."""
    import pandas as pd
    import trino as trino_client

    conn = trino_client.dbapi.connect(host=TRINO_HOST, port=TRINO_PORT, user=user, catalog=catalog)
    try:
        cur = conn.cursor()
        cur.execute(sql.strip().rstrip(";"))
        zeilen = cur.fetchall()
        spalten = [d[0] for d in cur.description] if cur.description else []
        return pd.DataFrame(zeilen, columns=spalten)
    finally:
        conn.close()


def registrieren(schema: str, tabelle: str, pfad: str | None = None) -> None:
    """Macht eine von Spark oder delta-rs geschriebene Delta-Tabelle in Trino
    bekannt (Katalog delta). Ohne pfad: s3://lakehouse/<schema>/<tabelle>.
    Ist die Tabelle schon registriert, wird sie neu registriert."""
    pfad = s3(pfad or f"{BUCKET}/{schema}/{tabelle}")
    trino(f"CREATE SCHEMA IF NOT EXISTS delta.{schema} WITH (location = 's3://{BUCKET}/{schema}/')", user="admin")
    vorhanden = trino(
        f"SELECT count(*) AS n FROM delta.information_schema.tables "
        f"WHERE table_schema = '{schema}' AND table_name = '{tabelle}'", user="admin")["n"][0]
    if vorhanden:
        trino(f"CALL delta.system.unregister_table(schema_name => '{schema}', table_name => '{tabelle}')", user="admin")
    trino(f"CALL delta.system.register_table(schema_name => '{schema}', table_name => '{tabelle}', "
          f"table_location => '{pfad}')", user="admin")
    print(f"registriert: delta.{schema}.{tabelle} -> {pfad}")


# ─── Dateien im Object Storage ──────────────────────────────────────────

def dateien(pfad: str, mit_log: bool = False):
    """Alle Dateien unter pfad als DataFrame (pfad, mb).
    mit_log=False blendet _delta_log aus und zeigt nur Datendateien."""
    import pandas as pd
    from pyarrow import fs
    s3fs = s3_dateisystem()
    basis = _ohne_schema(pfad)
    einzel = s3fs.get_file_info(basis)
    if einzel.type == fs.FileType.File:          # einzelne Datei, z. B. CSV
        infos = [einzel]
    else:
        try:
            infos = s3fs.get_file_info(fs.FileSelector(basis, recursive=True))
        except FileNotFoundError:
            infos = []

    def relevant(i) -> bool:
        if i.type != fs.FileType.File:
            return False
        if mit_log:
            return True
        name = i.path.rsplit("/", 1)[-1]
        # _delta_log und Markerdateien wie _SUCCESS ausblenden
        return "_delta_log" not in i.path and not name.startswith(("_", "."))

    zeilen = [(i.path.split(basis + "/", 1)[-1], round((i.size or 0) / 1e6, 3))
              for i in infos if relevant(i)]
    return pd.DataFrame(zeilen, columns=["pfad", "mb"])


def dateistatistik(pfad: str) -> dict:
    """Anzahl, Gesamtgroesse und mittlere Groesse der Datendateien (ohne Log)."""
    d = dateien(pfad)
    n = len(d)
    return {
        "dateien": n,
        "gesamt_mb": round(float(d["mb"].sum()), 2),
        "mittel_mb": round(float(d["mb"].mean()), 3) if n else 0.0,
        "kleinste_mb": round(float(d["mb"].min()), 3) if n else 0.0,
    }


def delta_log(pfad: str):
    """Commit-Dateien im _delta_log einer Tabelle."""
    d = dateien(pfad, mit_log=True)
    return d[d["pfad"].str.startswith("_delta_log/")].reset_index(drop=True)


def commit(pfad: str, version: int) -> list[dict]:
    """Inhalt einer Commit-Datei (eine JSON-Aktion je Zeile), z. B.
    for a in commit(BRONZE + "/transaktionen", 0): print(list(a))"""
    s3fs = s3_dateisystem()
    datei = f"{_ohne_schema(pfad)}/_delta_log/{version:020d}.json"
    with s3fs.open_input_stream(datei) as f:
        return [json.loads(z) for z in f.read().decode().splitlines() if z.strip()]


# ─── Lücken ___ in den Übungen ──────────────────────────────────────────
# IPython speichert die drittletzte Ausgabe in der Variablen ___. Eine
# ungefüllte Lücke liefe sonst mit einem alten Wert weiter oder bräche mit
# einem irreführenden Fehler ab (z. B. "'str' object is not callable").
# Der Hook entfernt ___ vor jeder Zelle, damit eine offene Lücke mit
# "NameError: name '___' is not defined" abbricht.

def _luecke_entfernen(*_args) -> None:
    from IPython import get_ipython
    ip = get_ipython()
    if ip is not None:
        ip.user_ns.pop("___", None)


def _lueckenschutz_aktivieren() -> None:
    try:
        from IPython import get_ipython
    except ImportError:
        return
    ip = get_ipython()
    if ip is None or getattr(ip, "_lakehouse_lueckenschutz", False):
        return
    ip.events.register("pre_run_cell", _luecke_entfernen)
    ip._lakehouse_lueckenschutz = True
    _luecke_entfernen()


_lueckenschutz_aktivieren()
