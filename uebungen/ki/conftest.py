"""pytest-Setup für die KI-Tests: kleine lokale SparkSession, Modul bereinigung
aus uebungen/lab3 (oder aus BEREINIGUNG_PFAD, z. B. für die Musterlösung)."""

import os
import sys
from pathlib import Path

import pytest

UEBUNGEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, os.environ.get("BEREINIGUNG_PFAD", str(UEBUNGEN / "lab3")))


@pytest.fixture(scope="session")
def spark():
    from pyspark.sql import SparkSession
    s = (SparkSession.builder.master("local[1]").appName("tests")
         .config("spark.sql.shuffle.partitions", 1)
         .config("spark.ui.enabled", False)
         .getOrCreate())
    s.sparkContext.setLogLevel("ERROR")
    yield s
