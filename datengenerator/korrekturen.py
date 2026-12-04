#!/usr/bin/env python3
"""Erzeugt korrekturen.csv fuer das MERGE in Lab 1: eine Nachlieferung des
Kernbanksystems mit
  - 2.000 Korrekturen bestehender Transaktionen (Betrag oder Status geaendert)
  -   500 neuen Transaktionen, die im ersten Abzug fehlten

Deterministisch (--seed), liest die IDs aus transaktionen.csv.

    python3 korrekturen.py --roh daten/roh
"""

import argparse
import csv
import random
from pathlib import Path

FELDER = ["transaktion_id", "konto_id", "haendler_id", "betrag", "waehrung",
          "zeitpunkt", "kanal", "status"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--roh", default="daten/roh")
    p.add_argument("--seed", type=int, default=4711)
    a = p.parse_args()
    roh = Path(a.roh)
    rng = random.Random(a.seed)

    with (roh / "transaktionen.csv").open(encoding="utf-8") as f:
        zeilen = [z for z in csv.DictReader(f) if z["betrag"] and z["zeitpunkt"].startswith("2026-")]
    # eindeutige, saubere Zeilen als Basis fuer Korrekturen
    basis = list({z["transaktion_id"]: z for z in zeilen}.values())
    rng.shuffle(basis)

    aus = []
    for z in basis[:2000]:
        k = dict(z)
        if rng.random() < 0.5:
            k["status"] = "storniert"
        else:
            k["betrag"] = f"{round(float(k['betrag']) * rng.choice([0.5, 0.9, 1.1, 2.0]), 2)}"
        aus.append(k)
    max_id = max(int(z["transaktion_id"][1:]) for z in zeilen)
    for i in range(1, 501):
        n = dict(rng.choice(basis))
        n["transaktion_id"] = f"T{max_id + i:09d}"
        n["status"] = "gebucht"
        aus.append(n)

    with (roh / "korrekturen.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FELDER)
        w.writeheader()
        w.writerows(aus)
    print(f"[korrekturen] {len(aus)} Zeilen (2000 Korrekturen, 500 neu) -> {roh / 'korrekturen.csv'}")


if __name__ == "__main__":
    main()
