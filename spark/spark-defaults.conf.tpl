# Vorlage, init.sh ersetzt die Platzhalter und schreibt das Ergebnis nach
# $SPARK_HOME/conf/spark-defaults.conf (SPARK_HOME = pyspark-Paket im venv).
# Damit erbt jede SparkSession.builder.getOrCreate() diese Werte.

# ─── Lokaler Modus im Workspace ────────────────────────────────────────
# Driver und Executor laufen im selben Prozess (Coder-Workspace, kein Cluster).
spark.master                       local[4]
spark.driver.memory                2g
spark.sql.shuffle.partitions       8
spark.ui.port                      4040
# Python-Worker mit demselben Python wie der Driver. Wirkt fuer spark-submit;
# fuer Notebooks und Skripte setzt init.sh PYSPARK_PYTHON im venv.
spark.pyspark.python               __PYTHON__
spark.pyspark.driver.python        __PYTHON__

# ─── Delta Lake ────────────────────────────────────────────────────────
# Delta, S3A (passend zur Hadoop-Version von pyspark) und Kafka-Quelle (Lab 2)
spark.jars.packages                io.delta:delta-spark_2.13:__DELTA_VERSION__,org.apache.hadoop:hadoop-aws:__HADOOP_VERSION__,org.apache.spark:spark-sql-kafka-0-10_2.13:__SPARK_VERSION__
spark.sql.extensions               io.delta.sql.DeltaSparkSessionExtension
spark.sql.catalog.spark_catalog    org.apache.spark.sql.delta.catalog.DeltaCatalog

# ─── Object Storage: SeaweedFS im Workspace (S3A) ─────────────────────
# Tabellen liegen unter s3a://lakehouse/...
spark.hadoop.fs.s3a.endpoint                 __S3_ENDPOINT__
spark.hadoop.fs.s3a.access.key               __S3_ACCESS_KEY__
spark.hadoop.fs.s3a.secret.key               __S3_SECRET_KEY__
spark.hadoop.fs.s3a.path.style.access        true
spark.hadoop.fs.s3a.connection.ssl.enabled   false
spark.hadoop.fs.s3a.endpoint.region          us-east-1

# ─── Adaptive Query Execution ─────────────────────────────────────────
spark.sql.adaptive.enabled                     true
spark.sql.adaptive.coalescePartitions.enabled  true
