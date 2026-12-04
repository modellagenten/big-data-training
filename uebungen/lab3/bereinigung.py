"""Lab 3: Bereinigung der Transaktionen (Bronze -> Silver).

Die Logik steht in einer Datei und nicht im Notebook, damit man sie testen
kann (pytest, Schritt 6 im Notebook). Das Notebook ruft die Funktionen nur auf.

vereinheitlichen und anreichern sind fertig: Lies sie und vergleiche mit der
Spezifikation. In bereinigen gibt es drei Lücken (___). Ersetze sie, dann im
Notebook die Zelle mit importlib.reload ausführen.

Spezifikation
-------------
vereinheitlichen(batch, events)
    Bringt bronze.transaktionen und bronze.transaktionen_events auf dieselben
    Spalten: transaktion_id, konto_id, haendler_id, betrag, waehrung,
    zeitpunkt, kanal, status, _geladen_am. Neue Spalte quelle = "batch" bzw.
    "stream".

bereinigen(df) -> (sauber, quarantaene)
    1. Duplikate: Je transaktion_id bleibt genau eine Zeile, die mit dem
       neuesten _geladen_am.
    2. waehrung: Leerzeichen entfernen, Großschreibung ("eur", " Eur" -> "EUR").
    3. zeitpunkt: in einen Timestamp umwandeln. Was sich nicht parsen lässt,
       wird NULL (kein Fehler).
    4. Regeln, in dieser Reihenfolge. Der erste Verstoß bestimmt die Spalte
       grund, die Zeile geht in die Quarantäne:
         betrag ist NULL                                   -> "betrag_fehlt"
         betrag < 0 und kanal ist nicht "Ueberweisung"     -> "betrag_negativ"
         zeitpunkt ist NULL                                -> "zeitpunkt_ungueltig"
         waehrung ist nicht "EUR"                          -> "waehrung_unbekannt"
       Negative Beträge bei Überweisungen sind Gutschriften und gültig.
    5. Keine Zeile geht verloren: Zeilen in sauber + Zeilen in quarantaene =
       Anzahl eindeutiger transaktion_id. sauber hat keine Spalte grund.

anreichern(tx, konten, kunden, haendler) -> (silver, quarantaene)
    Join mit Konten (kunde_id, iban, kontotyp), Kunden (name, region, segment)
    und Händlern (haendler_name, kategorie, land). Neue Spalten datum und
    monat ("yyyy-MM"). Transaktionen, deren konto_id es nicht gibt, gehen mit
    grund = "konto_unbekannt" in die Quarantäne.

Doku
----
Window-Funktionen: https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.Window.html
Spaltenfunktionen (trim, upper, when, ...): https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/functions.html
"""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

SPALTEN = ["transaktion_id", "konto_id", "haendler_id", "betrag", "waehrung",
           "zeitpunkt", "kanal", "status", "_geladen_am"]


def vereinheitlichen(batch: DataFrame, events: DataFrame) -> DataFrame:
    """Batch-Transaktionen und Kafka-Events in ein Schema bringen, Herkunft merken."""
    # unionByName verbindet nach Spaltennamen, nicht nach Position. Zusatzspalten
    # (monat im Batch, _kafka_* in den Events) fallen durch das select weg.
    return (batch.select(*SPALTEN).withColumn("quelle", F.lit("batch"))
            .unionByName(events.select(*SPALTEN).withColumn("quelle", F.lit("stream"))))


def bereinigen(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Gibt (sauber, quarantaene) zurück. Keine Zeile geht verloren:
    count(sauber) + count(quarantaene) == Anzahl eindeutiger transaktion_id."""

    # 1. Duplikate: Die Zeilen je transaktion_id werden nummeriert, die neueste
    #    Ladung bekommt Rang 1. Ein Window braucht einen Shuffle: alle Zeilen
    #    einer ID müssen auf denselben Executor.
    #    LÜCKE 1: Wonach wird sortiert, damit die neueste Ladung vorne steht?
    w = Window.partitionBy("transaktion_id").orderBy(___)
    eindeutig = df.withColumn("_rang", F.row_number().over(w)).filter("_rang = 1").drop("_rang")

    # 2. Normalisieren
    #    LÜCKE 2: " eur " -> "EUR". Zwei Spaltenfunktionen ineinander.
    normal = (eindeutig
              .withColumn("waehrung", ___)
              .withColumn("zeitpunkt", F.try_to_timestamp("zeitpunkt")))   # NULL statt Fehler

    # 3. Regeln prüfen. Eine when-Kette liefert den ersten Treffer, ohne
    #    Treffer NULL. Die Reihenfolge ist Teil der Spezifikation.
    #    LÜCKE 3: Bedingung für "betrag_negativ" (Überweisungen ausnehmen).
    grund = (F.when(F.col("betrag").isNull(), "betrag_fehlt")
             .when(___, "betrag_negativ")
             .when(F.col("zeitpunkt").isNull(), "zeitpunkt_ungueltig")
             .when(F.col("waehrung") != "EUR", "waehrung_unbekannt"))
    geprueft = normal.withColumn("grund", grund)

    # Aufteilen statt löschen: Jede Zeile landet in genau einem der beiden Teile.
    sauber = geprueft.filter(F.col("grund").isNull()).drop("grund")
    quarantaene = geprueft.filter(F.col("grund").isNotNull())
    return sauber, quarantaene


def anreichern(tx: DataFrame, konten: DataFrame, kunden: DataFrame, haendler: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Join mit Stammdaten. Transaktionen ohne bekanntes Konto gehen in die
    Quarantäne (Grund konto_unbekannt). Gibt (silver, quarantaene) zurück."""
    k = konten.select("konto_id", "kunde_id", "iban", "kontotyp")
    c = kunden.select("kunde_id", "name", "region", "segment")
    h = haendler.select("haendler_id", F.col("name").alias("haendler_name"), "kategorie", "land")

    # left statt inner: Ein inner join würde verwaiste Transaktionen still
    # verlieren. So sind sie da, haben aber keine kunde_id.
    mit_konto = tx.join(k, "konto_id", "left")
    verwaist = (mit_konto.filter(F.col("kunde_id").isNull())
                .select(*tx.columns).withColumn("grund", F.lit("konto_unbekannt")))
    silver = (mit_konto.filter(F.col("kunde_id").isNotNull())
              .join(c, "kunde_id", "left")
              .join(F.broadcast(h), "haendler_id", "left")   # kleine Tabelle an alle Executors
              .withColumn("datum", F.to_date("zeitpunkt"))
              .withColumn("monat", F.date_format("zeitpunkt", "yyyy-MM")))
    return silver, verwaist
