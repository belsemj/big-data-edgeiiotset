from elasticsearch import Elasticsearch

es = Elasticsearch("http://localhost:9200")
print("Connecté :", es.info()["version"]["number"])

INDEX = "iot-intrusion"

mapping = {
    "mappings": {
        "properties": {
            "@timestamp": {"type": "date"},
            # Labels (keyword = agrégeables dans Kibana)
            "attack_label": {"type": "integer"},   # 0 = normal, 1 = attaque
            "attack_type": {"type": "keyword"},    # vrai type (Normal, DDoS_UDP, ...)
            "predicted_label": {"type": "integer"},
            "predicted_type": {"type": "keyword"},
            "correct": {"type": "boolean"},    # prédiction juste ou non
        }
    },
    # Les autres colonnes (features numériques) seront mappées automatiquement
    "settings": {"number_of_shards": 1, "number_of_replicas": 0}
}

# (Re)création propre de l'index
if es.indices.exists(index=INDEX):
    es.indices.delete(index=INDEX)
    print("Ancien index supprimé.")
es.indices.create(index=INDEX, body=mapping)
print(f"Index '{INDEX}' créé ✅")
