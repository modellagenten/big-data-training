#!/usr/bin/env python3
"""Event-Generator fuer Lab 2: schreibt laufend Transaktions-Events als JSON
in ein Kafka-Topic.

    python3 eventgen.py                       # 20 Events/s, Topic transaktionen
    python3 eventgen.py --eps 200 --dauer 60  # Lastspitze fuer 60 Sekunden
    python3 eventgen.py --schema-v2           # neues Feld "geraet" (Schema-Aenderung)

Kafka laeuft im Workspace (Repo getted-started) unter localhost:9092.
"""

import argparse
import json
import random
import time
from datetime import datetime, timezone

from kafka import KafkaProducer

KANAELE = ["Karte", "Karte", "Karte", "Online", "Online", "Ueberweisung"]


def baue_event(rng: random.Random, i: int, v2: bool) -> dict:
    ev = {
        "transaktion_id": f"S{int(time.time())}{i:07d}",
        "konto_id": f"A{rng.randint(1, 35000):07d}",
        "haendler_id": f"H{rng.randint(1, 2000):05d}",
        "betrag": round(rng.lognormvariate(3.2, 1.0), 2),
        "waehrung": "EUR",
        "zeitpunkt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "kanal": rng.choice(KANAELE),
        "status": "gebucht",
    }
    if v2:
        ev["geraet"] = rng.choice(["ios", "android", "web", "terminal"])
    return ev


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bootstrap", default="localhost:9092")
    p.add_argument("--topic", default="transaktionen")
    p.add_argument("--eps", type=int, default=20, help="Events pro Sekunde")
    p.add_argument("--dauer", type=int, default=0, help="Sekunden, 0 = endlos")
    p.add_argument("--schema-v2", action="store_true")
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()

    rng = random.Random(a.seed)
    producer = KafkaProducer(
        bootstrap_servers=a.bootstrap,
        key_serializer=lambda k: k.encode(),
        value_serializer=lambda v: json.dumps(v).encode(),
    )
    print(f"[eventgen] {a.bootstrap} -> {a.topic}, {a.eps} Events/s", flush=True)
    ende = time.time() + a.dauer if a.dauer else None
    i = 0
    try:
        while ende is None or time.time() < ende:
            t0 = time.time()
            for _ in range(a.eps):
                i += 1
                ev = baue_event(rng, i, a.schema_v2)
                producer.send(a.topic, key=ev["konto_id"], value=ev)
            producer.flush()
            if i % (a.eps * 10) == 0:
                print(f"[eventgen] {i} Events gesendet", flush=True)
            time.sleep(max(0.0, 1.0 - (time.time() - t0)))
    except KeyboardInterrupt:
        pass
    finally:
        producer.flush()
        print(f"[eventgen] beendet nach {i} Events", flush=True)


if __name__ == "__main__":
    main()
