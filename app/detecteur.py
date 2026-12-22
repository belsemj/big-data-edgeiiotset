"""Préparation des flux réseau et prédiction.

Ce fichier est partagé par entrainer.py et app.py : le modèle reçoit donc
exactement le même format pendant l'entraînement et dans l'application.
"""

from pathlib import Path

import joblib
import pandas as pd

DOSSIER_MODELE = Path(__file__).resolve().parent / "modele"

# Variables lues par le modèle : les mêmes que dans le notebook W2.
NUMERIQUES = [
    "arp.opcode", "arp.hw.size",
    "icmp.checksum", "icmp.seq_le", "icmp.unused",
    "http.content_length", "http.response", "http.tls_port",
    "tcp.ack", "tcp.ack_raw", "tcp.checksum", "tcp.connection.fin",
    "tcp.connection.rst", "tcp.connection.syn", "tcp.connection.synack",
    "tcp.flags", "tcp.flags.ack", "tcp.len", "tcp.seq",
    "udp.stream", "udp.time_delta",
    "dns.qry.name", "dns.qry.qu", "dns.qry.type", "dns.retransmission",
    "dns.retransmit_request", "dns.retransmit_request_in",
    "mqtt.conflag.cleansess", "mqtt.conflags", "mqtt.hdrflags", "mqtt.len",
    "mqtt.msg_decoded_as", "mqtt.msgtype", "mqtt.proto_len", "mqtt.topic_len",
    "mqtt.ver", "mbtcp.len", "mbtcp.trans_id", "mbtcp.unit_id",
]
TEXTES = [
    "http.request.method", "http.referer", "http.request.version",
    "dns.qry.name.len", "mqtt.conack.flags", "mqtt.protoname", "mqtt.topic",
]
COLONNES = NUMERIQUES + TEXTES

# ingest.py écrit tcp_flags au lieu de tcp.flags : on accepte les deux noms.
NOMS_ELASTIC = {c.replace(".", "_"): c for c in COLONNES}

FAMILLES = {
    "DDoS": ["DDoS_UDP", "DDoS_ICMP", "DDoS_TCP", "DDoS_HTTP"],
    "Reconnaissance": ["Port_Scanning", "Vulnerability_scanner", "Fingerprinting"],
    "Injection": ["SQL_injection", "XSS", "Uploading"],
    "Malware": ["Backdoor", "Password", "Ransomware"],
    "Interception": ["MITM"],
}

DESCRIPTIONS = {
    "Normal": "Échange habituel entre un capteur et son serveur.",
    "DDoS_UDP": "Le serveur est noyé sous des paquets UDP.",
    "DDoS_ICMP": "Le serveur est noyé sous des requêtes ping.",
    "DDoS_TCP": "Des demandes de connexion TCP en masse épuisent le serveur.",
    "DDoS_HTTP": "Des requêtes web en masse saturent le serveur.",
    "Port_Scanning": "L'attaquant cherche les ports ouverts.",
    "Vulnerability_scanner": "Un outil teste les failles connues du site.",
    "Fingerprinting": "L'attaquant cherche à identifier le système utilisé.",
    "SQL_injection": "Du code SQL est glissé dans une requête web.",
    "XSS": "Du code JavaScript est glissé dans une page web.",
    "Uploading": "Un fichier malveillant est envoyé au serveur.",
    "Backdoor": "Un accès caché est ouvert sur la machine.",
    "Password": "L'attaquant essaie des mots de passe en série.",
    "Ransomware": "Un logiciel chiffre les fichiers contre une rançon.",
    "MITM": "L'attaquant intercepte les échanges entre deux machines.",
}


def preparer(flux):
    """Remet un tableau de flux au format attendu par le modèle."""
    flux = flux.rename(columns=lambda c: NOMS_ELASTIC.get(str(c).strip(), str(c).strip()))
    absentes = [c for c in COLONNES if c not in flux.columns]
    if absentes:
        raise ValueError("Colonnes absentes : " + ", ".join(absentes))

    x = flux[COLONNES].copy()
    for c in NUMERIQUES:
        x[c] = pd.to_numeric(x[c], errors="coerce").fillna(0.0).astype(float)
    for c in TEXTES:
        # Le dataset écrit le même zéro de deux façons : "0" ou "0.0", selon le type
        # de trafic. On garde une seule écriture. Sinon, le modèle reconnaît la façon
        # d'écrire le zéro au lieu de reconnaître l'attaque.
        texte = x[c].astype(object).where(x[c].notna(), "0").astype(str).str.strip()
        x[c] = texte.replace({"0.0": "0", "": "0"})
    return x


def charger():
    """Charge le modèle entraîné par entrainer.py."""
    modele = joblib.load(DOSSIER_MODELE / "modele.joblib")
    modele.named_steps["foret"].n_jobs = 1
    return modele


def predire(modele, flux):
    """Renvoie le type prédit, la confiance (0 à 1) et toutes les probabilités."""
    probas = pd.DataFrame(
        modele.predict_proba(preparer(flux)), columns=modele.classes_, index=flux.index
    )
    return probas.idxmax(axis=1), probas.max(axis=1), probas


def qualifier(reel, predit):
    """Compare la réponse du modèle au type réel du flux."""
    if reel == predit:
        return "Correct"
    if reel == "Normal":
        return "Fausse alerte"
    if predit == "Normal":
        return "Attaque manquée"
    return "Mauvais type"
