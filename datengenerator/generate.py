#!/usr/bin/env python3
"""Synthetische Zahlungsverkehrsdaten fuer die Labs (Kunden, Konten, Haendler,
Transaktionen). Alle Daten sind erfunden, deterministisch ueber --seed.

Bewusst eingebaute Datenqualitaetsprobleme in den Transaktionen (fuer Lab 3):
  - doppelte Transaktionen (gleiche transaktion_id)
  - fehlende Betraege, negative Betraege ausserhalb von Gutschriften
  - Waehrung uneinheitlich geschrieben ("EUR", "eur", " Eur")
  - unparsebare Zeitstempel
  - Konto-IDs ohne passendes Konto (verwaiste Fremdschluessel)

Aufruf:
    python3 generate.py --out daten/roh --transaktionen 500000
"""

import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

REGIONEN = ["Nord", "Sued", "West", "Ost"]
SEGMENTE = ["Privat", "Privat", "Privat", "Geschaeft"]
VORNAMEN = ["Anna", "Ben", "Clara", "David", "Elif", "Finn", "Greta", "Hannes",
            "Ida", "Jonas", "Karla", "Leon", "Mila", "Noah", "Olga", "Paul",
            "Rosa", "Sami", "Tilda", "Umut", "Vera", "Willi", "Yara", "Zoe"]
NACHNAMEN = ["Albers", "Brandt", "Cordes", "Dietz", "Ebert", "Franke", "Gruber",
             "Hahn", "Iske", "Jansen", "Kruse", "Lorenz", "Maas", "Nowak",
             "Otte", "Peters", "Quast", "Ritter", "Simon", "Thiel", "Ulrich",
             "Voss", "Wolff", "Zander"]
KATEGORIEN = {  # MCC -> Kategorie
    "5411": "Lebensmittel", "5812": "Gastronomie", "5541": "Tankstelle",
    "5732": "Elektronik", "5691": "Bekleidung", "4111": "Nahverkehr",
    "4511": "Fluggesellschaft", "5912": "Apotheke", "5942": "Buecher",
    "7011": "Hotel", "5999": "Online-Handel", "6011": "Bargeld",
}
HAENDLER_STAMM = ["Markt", "Shop", "Haus", "Center", "Express", "Welt", "Punkt"]
KANAELE = ["Karte", "Karte", "Karte", "Online", "Online", "Ueberweisung", "Lastschrift"]
STATUS = ["gebucht"] * 18 + ["storniert", "abgelehnt"]
LAENDER = ["DE"] * 16 + ["AT", "NL", "FR", "IT"]


def iban(rng: random.Random) -> str:
    return "DE" + f"{rng.randint(10, 99)}" + "".join(str(rng.randint(0, 9)) for _ in range(18))


def schreibe_csv(pfad: Path, felder: list[str], zeilen) -> int:
    n = 0
    with pfad.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(felder)
        for z in zeilen:
            w.writerow(z)
            n += 1
    return n


def erzeuge(out: Path, anz_kunden: int, anz_tx: int, seed: int) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)

    # Kunden
    kunden = []
    for i in range(1, anz_kunden + 1):
        vn, nn = rng.choice(VORNAMEN), rng.choice(NACHNAMEN)
        kunden.append([
            f"K{i:06d}", f"{vn} {nn}",
            f"{vn.lower()}.{nn.lower()}{i}@example.org",
            rng.choice(REGIONEN), rng.choice(SEGMENTE), rng.randint(1945, 2006),
        ])
    schreibe_csv(out / "kunden.csv",
                 ["kunde_id", "name", "email", "region", "segment", "geburtsjahr"], kunden)

    # Konten: 1 bis 3 je Kunde
    konten = []
    k = 0
    for kd in kunden:
        for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
            k += 1
            eroeffnet = datetime(2010, 1, 1) + timedelta(days=rng.randint(0, 5400))
            konten.append([f"A{k:07d}", kd[0], iban(rng),
                           rng.choice(["Giro", "Giro", "Kreditkarte", "Tagesgeld"]),
                           eroeffnet.date().isoformat()])
    schreibe_csv(out / "konten.csv",
                 ["konto_id", "kunde_id", "iban", "kontotyp", "eroeffnet_am"], konten)

    # Haendler
    haendler = []
    mccs = list(KATEGORIEN)
    for i in range(1, 2001):
        mcc = rng.choice(mccs)
        haendler.append([f"H{i:05d}",
                         f"{rng.choice(NACHNAMEN)} {KATEGORIEN[mcc]}-{rng.choice(HAENDLER_STAMM)}",
                         mcc, KATEGORIEN[mcc], rng.choice(LAENDER)])
    schreibe_csv(out / "haendler.csv",
                 ["haendler_id", "name", "mcc", "kategorie", "land"], haendler)

    # Transaktionen
    start = datetime(2026, 1, 1)
    sekunden = int((datetime(2026, 10, 31) - start).total_seconds())
    konto_ids = [ko[0] for ko in konten]

    def tx():
        letzte = None
        for i in range(1, anz_tx + 1):
            # ca. 0,5 % Duplikate: vorige Zeile erneut ausgeben
            if letzte is not None and rng.random() < 0.005:
                yield letzte
                continue
            kanal = rng.choice(KANAELE)
            betrag = round(rng.lognormvariate(3.2, 1.0), 2)
            if kanal == "Ueberweisung" and rng.random() < 0.3:
                betrag = -betrag  # Gutschrift
            zeit = (start + timedelta(seconds=rng.randint(0, sekunden))).strftime("%Y-%m-%d %H:%M:%S")
            waehrung = "EUR"
            konto = rng.choice(konto_ids)
            r = rng.random()
            if r < 0.003:
                betrag = ""                       # fehlender Betrag
            elif r < 0.005:
                betrag = -abs(float(betrag or 1))  # negativ ohne Gutschrift-Kanal
            elif r < 0.015:
                waehrung = rng.choice(["eur", " Eur", "EUR "])
            elif r < 0.017:
                zeit = rng.choice(["31.02.2026 10:00", "", "2026-13-01 00:00:00"])
            elif r < 0.019:
                konto = f"A{rng.randint(9000000, 9999999)}"  # verwaist
            zeile = [f"T{i:09d}", konto, f"H{rng.randint(1, 2000):05d}", betrag,
                     waehrung, zeit, kanal, rng.choice(STATUS)]
            letzte = zeile
            yield zeile

    n = schreibe_csv(out / "transaktionen.csv",
                     ["transaktion_id", "konto_id", "haendler_id", "betrag", "waehrung",
                      "zeitpunkt", "kanal", "status"], tx())

    meta = {"seed": seed, "kunden": len(kunden), "konten": len(konten),
            "haendler": len(haendler), "transaktionen": n,
            "erzeugt": datetime.now().isoformat(timespec="seconds")}
    (out / "_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[datengenerator] {meta}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="daten/roh")
    p.add_argument("--kunden", type=int, default=20000)
    p.add_argument("--transaktionen", type=int, default=500000)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    erzeuge(Path(a.out), a.kunden, a.transaktionen, a.seed)


if __name__ == "__main__":
    main()
