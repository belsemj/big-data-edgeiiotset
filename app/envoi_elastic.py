"""Envoi des prédictions de la simulation vers Elasticsearch.

L'application marche aussi sans Elasticsearch, par exemple une fois en ligne :
dans ce cas, connecte() renvoie False et rien n'est envoyé.
"""

import logging
import os
from datetime import datetime, timedelta, timezone

from elasticsearch import Elasticsearch, helpers

ES_URL = os.environ.get("ES_URL", "http://localhost:9200")
KIBANA_URL = os.environ.get("KIBANA_URL", "http://localhost:5601")
INDEX = "iot-live"
TABLEAU_DE_BORD = f"{KIBANA_URL}/app/dashboards#/view/iot-live-dashboard"

# Mêmes champs que l'index iot-predictions, avec en plus la confiance et le scénario.
CHAMPS = {
    "@timestamp": {"type": "date"},
    "attack_type": {"type": "keyword"},
    "predicted_type": {"type": "keyword"},
    "attack_label": {"type": "integer"},
    "predicted_label": {"type": "integer"},
    "correct": {"type": "boolean"},
    "confiance": {"type": "float"},
    "scenario": {"type": "keyword"},
}

logging.getLogger("elastic_transport").setLevel(logging.ERROR)


def creer_client():
    return Elasticsearch(ES_URL, request_timeout=3, max_retries=0)


def connecte(client):
    try:
        return bool(client.ping())
    except Exception:
        return False


def envoyer(client, lot, scenario):
    """Ajoute un lot de prédictions à l'index iot-live, créé au premier envoi."""
    if not client.indices.exists(index=INDEX):
        client.indices.create(
            index=INDEX,
            mappings={"properties": CHAMPS},
            settings={"number_of_shards": 1, "number_of_replicas": 0},
        )
    maintenant = datetime.now(timezone.utc)
    documents = []
    for i, f in enumerate(lot.itertuples(index=False)):
        # Les flux d'un lot arrivent pendant la même seconde : on les répartit dedans.
        instant = maintenant - timedelta(seconds=i / len(lot))
        documents.append({"_index": INDEX, "_source": {
            "@timestamp": instant.isoformat(),
            "attack_type": str(f.reel),
            "predicted_type": str(f.predit),
            "attack_label": int(f.reel != "Normal"),
            "predicted_label": int(f.predit != "Normal"),
            "correct": bool(f.reel == f.predit),
            "confiance": float(f.confiance),
            "scenario": scenario,
        }})
    envoyes, erreurs = helpers.bulk(client, documents, raise_on_error=False)
    if erreurs:
        raise RuntimeError(f"{len(erreurs)} documents refusés, premier motif : {erreurs[0]}")
    return envoyes
