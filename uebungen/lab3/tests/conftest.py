import os
import sys
from pathlib import Path

import pytest

# Testet uebungen/lab3/bereinigung.py (eigene Lösung).
# Ausführen: .venv/bin/python -m pytest uebungen/lab3/tests -q
sys.path.insert(0, os.environ.get("BEREINIGUNG_PFAD", str(Path(__file__).resolve().parent.parent)))


@pytest.fixture(scope="session")
def spark():
    from pyspark.sql import SparkSession
    s = (SparkSession.builder.master("local[1]").appName("tests")
         .config("spark.sql.shuffle.partitions", 1)
         .config("spark.ui.enabled", False)
         .getOrCreate())
    s.sparkContext.setLogLevel("ERROR")
    yield s
