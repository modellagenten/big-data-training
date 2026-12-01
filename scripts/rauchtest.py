#!/usr/bin/env python3
"""Rauchtest der Lakehouse-Kette: Spark schreibt eine Delta-Tabelle ins MinIO,
Trino registriert sie im Metastore und liest sie wieder.

Aufruf: .venv/bin/python scripts/rauchtest.py
"""

import sys
import time

PFAD = "s3a://lakehouse/_rauchtest/delta_check"
TRINO_PFAD = "s3://lakehouse/_rauchtest/delta_check"


def spark_teil() -> None:
    from pyspark.sql import SparkSession

    t0 = time.time()
    spark = SparkSession.builder.appName("rauchtest").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    df = spark.range(0, 1000).withColumnRenamed("id", "nr")
    df.write.format("delta").mode("overwrite").save(PFAD)
    n = spark.read.format("delta").load(PFAD).count()
    spark.stop()
    assert n == 1000, f"Spark liest {n} statt 1000 Zeilen"
    print(f"[rauchtest] Spark/Delta ok ({time.time() - t0:.0f}s)")


def trino_teil() -> None:
    import trino

    conn = trino.dbapi.connect(host="localhost", port=8085, user="rauchtest", catalog="delta")
    cur = conn.cursor()

    def sql(q):
        cur.execute(q)
        return cur.fetchall()

    sql("CREATE SCHEMA IF NOT EXISTS delta._rauchtest WITH (location = 's3://lakehouse/_rauchtest/')")
    sql("DROP TABLE IF EXISTS delta._rauchtest.delta_check")
    sql(f"CALL delta.system.register_table(schema_name => '_rauchtest', "
        f"table_name => 'delta_check', table_location => '{TRINO_PFAD}')")
    n = sql("SELECT count(*) FROM delta._rauchtest.delta_check")[0][0]
    # Abmelden, die Dateien bleiben (unregister loescht nicht)
    sql("CALL delta.system.unregister_table(schema_name => '_rauchtest', table_name => 'delta_check')")
    assert n == 1000, f"Trino liest {n} statt 1000 Zeilen"
    print("[rauchtest] Trino/Metastore ok")


if __name__ == "__main__":
    try:
        spark_teil()
        trino_teil()
    except Exception as e:  # noqa: BLE001
        print(f"[rauchtest] FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
