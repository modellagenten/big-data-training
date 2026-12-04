# %% [markdown]
# # Demos Grundlagentag (D1 bis D3)
# Zellenweise ausführen (VS Code oder Jupyter). Drehbuch: README.md

# %%
from delta.tables import DeltaTable
from pyspark.sql import functions as F

from lakehouse import ROH, commit, dateistatistik, delta_log, registrieren, spark_session, trino

spark = spark_session("demo")
DEMO = "s3a://lakehouse/demo/transaktionen"

# %% [markdown]
# ## D1: Dateien statt Datenbank

# %%
print("CSV:", dateistatistik(f"{ROH}/transaktionen.csv"))
df = spark.read.option("header", True).option("inferSchema", True).csv(f"{ROH}/transaktionen.csv")
df.write.format("delta").mode("overwrite").option("overwriteSchema", True).save(DEMO)
print("Delta:", dateistatistik(DEMO))
print(delta_log(DEMO))

# %%
for aktion in commit(DEMO, 0):
    art = list(aktion)[0]
    if art == "add":
        print("add:", aktion["add"]["path"], aktion["add"]["stats"][:160], "...")
    else:
        print(art)

# %%
spark.sql(f"UPDATE delta.`{DEMO}` SET status = 'gesperrt' WHERE haendler_id = 'H00042'")
print(delta_log(DEMO))
letzte = DeltaTable.forPath(spark, DEMO).history(1).first()
print(letzte["operation"], letzte["operationMetrics"])
print("Dateien im Ordner:", dateistatistik(DEMO)["dateien"], "(alte und neue)")

# %%
print("gesperrt jetzt   :", spark.read.format("delta").load(DEMO).filter("status = 'gesperrt'").count())
print("gesperrt Version 0:", spark.read.format("delta").option("versionAsOf", 0).load(DEMO).filter("status = 'gesperrt'").count())

# %% [markdown]
# ## D2: Eine Abfrage, viele Dateien

# %%
registrieren("demo", "transaktionen")
print(trino("SELECT kanal, count(*) AS anzahl, round(sum(betrag)) AS umsatz FROM demo.transaktionen GROUP BY kanal ORDER BY umsatz DESC"))
# -> Trino-UI: Abfrage öffnen, Stages, Splits, gelesene Bytes

# %%
(df.withColumn("monat", F.date_format(F.try_to_timestamp("zeitpunkt"), "yyyy-MM"))
 .write.format("delta").mode("overwrite").partitionBy("monat").save("s3a://lakehouse/demo/transaktionen_monat"))
registrieren("demo", "transaktionen_monat")
print(trino("SELECT count(*) AS anzahl FROM demo.transaktionen_monat"))
print(trino("SELECT count(*) AS anzahl FROM demo.transaktionen_monat WHERE monat = '2026-03'"))
# -> Trino-UI: beide Abfragen vergleichen (Splits, Input)

# %% [markdown]
# ## D3: Superset anbinden

# %%
(spark.read.option("header", True).csv(f"{ROH}/haendler.csv")
 .write.format("delta").mode("overwrite").save("s3a://lakehouse/demo/haendler"))
registrieren("demo", "haendler")
trino("CREATE SCHEMA IF NOT EXISTS postgres.reporting", user="admin", catalog="postgres")
trino("DROP TABLE IF EXISTS postgres.reporting.demo_umsatz", user="admin", catalog="postgres")
trino("""
    CREATE TABLE postgres.reporting.demo_umsatz AS
    SELECT h.kategorie, t.monat, count(*) AS anzahl, round(sum(t.betrag), 2) AS umsatz
    FROM delta.demo.transaktionen_monat t
    JOIN delta.demo.haendler h ON h.haendler_id = t.haendler_id
    WHERE t.monat IS NOT NULL
    GROUP BY h.kategorie, t.monat
""", user="admin")
print(trino("SELECT * FROM postgres.reporting.demo_umsatz ORDER BY umsatz DESC LIMIT 5", user="admin"))
# -> Superset: Dataset reporting.demo_umsatz, Balkendiagramm Umsatz je Kategorie
