from elasticsearch import Elasticsearch

es = Elasticsearch("http://localhost:9200")
INDEX = "iot-intrusion"

# 1. Total
print("Total documents :", es.count(index=INDEX)["count"], "\n")

# 2. Répartition par type d'attaque (agrégation terms)
resp = es.search(index=INDEX, size=0, aggs={
    "par_type": {"terms": {"field": "attack_type", "size": 20}}
})
print("--- Répartition par type d'attaque ---")
for b in resp["aggregations"]["par_type"]["buckets"]:
    print(f"{b['key']:<25} {b['doc_count']}")

# 3. Normal vs Attaque (attack_label : 0 / 1)
resp = es.search(index=INDEX, size=0, aggs={
    "normal_vs_attaque": {"terms": {"field": "attack_label"}}
})
print("\n--- Normal (0) vs Attaque (1) ---")
for b in resp["aggregations"]["normal_vs_attaque"]["buckets"]:
    label = "Normal" if b["key"] == 0 else "Attaque"
    print(f"{label:<10} {b['doc_count']}")
