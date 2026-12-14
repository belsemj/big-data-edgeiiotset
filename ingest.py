import random
from datetime import datetime, timezone, timedelta
import os
import glob
import pandas as pd
import numpy as np
from elasticsearch import Elasticsearch, helpers

es = Elasticsearch("http://localhost:9200")
INDEX = "iot-intrusion"
DATASET = "ML-EdgeIIoT-dataset.csv"   # <-- corrige si le nom exact diffère

# Sécurité : si le nom ne colle pas, montre les CSV du dossier
if not os.path.exists(DATASET):
    print("Fichier introuvable. CSV présents :", glob.glob("*.csv"))
    raise SystemExit

print("Lecture du CSV...")
df = pd.read_csv(DATASET, low_memory=False)
print("Lignes:", len(df), "| Colonnes:", len(df.columns))

df.columns = [c.strip().replace(".", "_") for c in df.columns]   # <-- AJOUTE CETTE LIGNE

# Nettoyage : inf -> NaN (ES refuse les NaN/inf)
df = df.replace([np.inf, -np.inf], np.nan)

# Normalise les noms des colonnes cibles
rename = {}
for c in df.columns:
    cl = c.strip().lower()
    if cl == "attack_label":
        rename[c] = "attack_label"
    if cl == "attack_type":
        rename[c] = "attack_type"
df = df.rename(columns=rename)

now = datetime.now(timezone.utc)


def gen_docs(frame):
    for i, row in enumerate(frame.to_dict(orient="records")):
        doc = {k: (None if (isinstance(v, float) and pd.isna(v)) else v)
               for k, v in row.items()}
        # timestamp aléatoire dans les dernières 24 h
        doc["@timestamp"] = (now - timedelta(seconds=random.randint(0, 86400))).isoformat()
        yield {"_index": INDEX, "_id": i, "_source": doc}


print("Ingestion en cours (ça prend 1-2 min)...")
ok, errors = helpers.bulk(es, gen_docs(df), chunk_size=2000, raise_on_error=False)
print(f"Documents indexés : {ok}")
if errors:
    print(f"Erreurs : {len(errors)} | exemple : {errors[0]}")

es.indices.refresh(index=INDEX)
print("Total dans l'index :", es.count(index=INDEX)["count"])
