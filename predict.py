import numpy as np
import pandas as pd
import random
from datetime import datetime, timezone, timedelta
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from elasticsearch import Elasticsearch, helpers

# --- 1. Reproduire EXACTEMENT le pipeline W2 ---
df = pd.read_csv("ML-EdgeIIoT-dataset.csv", low_memory=False)
cols_a_supprimer = ["frame.time", "ip.src_host", "ip.dst_host", "arp.src.proto_ipv4",
                    "arp.dst.proto_ipv4", "http.file_data", "http.request.full_uri",
                    "icmp.transmit_timestamp", "http.request.uri.query", "tcp.options",
                    "tcp.payload", "tcp.srcport", "tcp.dstport", "udp.port", "mqtt.msg"]
df = df.drop(columns=cols_a_supprimer, errors="ignore").dropna().drop_duplicates()
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

le = LabelEncoder()
y = le.fit_transform(df["Attack_type"].astype(str))
X = df.drop(columns=["Attack_label", "Attack_type"])
cat = [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c])]
X = pd.get_dummies(X, columns=cat)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.4, random_state=42, stratify=y)
sc = StandardScaler()
X_train = sc.fit_transform(X_train)
X_test = sc.transform(X_test)

# --- 2. Random Forest (meilleur modèle W2) ---
print("Entraînement du Random Forest...")
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)
pred = clf.predict(X_test)

# --- 3. Décoder + construire le tableau de résultats ---
true_type = le.inverse_transform(y_test)
pred_type = le.inverse_transform(pred)
res = pd.DataFrame({
    "attack_type": true_type,
    "predicted_type": pred_type,
    "attack_label": (true_type != "Normal").astype(int),
    "predicted_label": (pred_type != "Normal").astype(int),
    "correct": (true_type == pred_type),
})
print("Jeu de test :", len(res), "| Accuracy :", round(res['correct'].mean(), 4))

# --- 4. Ingestion dans un nouvel index ---
es = Elasticsearch("http://localhost:9200")
INDEX = "iot-predictions"
mapping = {"mappings": {"properties": {
    "@timestamp": {"type": "date"},
    "attack_type": {"type": "keyword"},
    "predicted_type": {"type": "keyword"},
    "attack_label": {"type": "integer"},
    "predicted_label": {"type": "integer"},
    "correct": {"type": "boolean"},
}}}
if es.indices.exists(index=INDEX):
    es.indices.delete(index=INDEX)
es.indices.create(index=INDEX, body=mapping)

now = datetime.now(timezone.utc)


def gen(frame):
    for i, r in enumerate(frame.to_dict(orient="records")):
        yield {"_index": INDEX, "_id": i, "_source": {
            "attack_type": str(r["attack_type"]),
            "predicted_type": str(r["predicted_type"]),
            "attack_label": int(r["attack_label"]),
            "predicted_label": int(r["predicted_label"]),
            "correct": bool(r["correct"]),
            "@timestamp": (now - timedelta(seconds=random.randint(0, 86400))).isoformat(),
        }}


ok, errs = helpers.bulk(es, gen(res), chunk_size=2000, raise_on_error=False)
es.indices.refresh(index=INDEX)
print("Prédictions indexées :", es.count(index=INDEX)["count"])
if errs:
    print("Erreurs :", len(errs), "| ex:", errs[0])
