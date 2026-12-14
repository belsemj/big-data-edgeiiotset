# 🛡️ Détection d'intrusion IoT — Edge-IIoTset

> Projet du module **Big Data** (3TEL — ENIT) : détection d'intrusion sur réseaux IoT/IIoT à partir du dataset **Edge-IIoTset**, du pipeline Machine Learning jusqu'à la visualisation temps réel dans **Kibana**.

---

## 🎯 Objectif

Construire une chaîne complète de **détection d'intrusion** :
1. Entraîner des modèles de classification du type d'attaque réseau (scikit-learn puis PySpark).
2. Stocker les données et les prédictions dans **Elasticsearch**.
3. Visualiser le trafic et la **performance de détection** dans deux dashboards **Kibana**.

**Résultat clé :** Random Forest à **92,87 % d'accuracy** sur 15 classes, **0 attaque manquée** (aucune attaque classée « Normal »).

---

## 📂 Dataset — Edge-IIoTset

- **Fichier :** `ML-EdgeIIoT-dataset.csv` (version ML-ready)
- **Volume :** 157 800 flux × 63 features
- **Cible :** `Attack_type` — **15 classes** (trafic *Normal* + 14 types d'attaques)
- **Catégories d'attaques :** DDoS (UDP/ICMP/TCP/HTTP), Ransomware, SQL_injection, Uploading, Backdoor, Vulnerability_scanner, Port_Scanning, XSS, Password, MITM, Fingerprinting

> ⚠️ Le CSV n'est pas versionné (trop volumineux). À placer à la racine du projet avant exécution.

---

## 🏗️ Architecture

```
CSV Edge-IIoTset
      │
      ├──► W2 : Pipeline ML scikit-learn  ───┐
      ├──► W3 : Pipeline PySpark / MLlib     │  (modèles de classification)
      │                                      │
      ▼                                      ▼
  ingest.py                             predict.py
      │                                      │
      ▼                                      ▼
 Elasticsearch                        Elasticsearch
 index : iot-intrusion               index : iot-predictions
 (157 800 flux bruts)                (60 879 flux de test + prédictions)
      │                                      │
      └──────────────┬───────────────────────┘
                     ▼
                  KIBANA
      ┌──────────────┴───────────────┐
 Dashboard 1                    Dashboard 2
 « Détection d'intrusion »      « Performance de détection »
 (descriptif du trafic)         (évaluation du modèle)
```

---

## 🗂️ Structure du dépôt

```
big-data-edgeiiotset/
├── W2_EdgeIIoTset.ipynb        # Pipeline ML scikit-learn (LogReg, Arbre, Random Forest)
├── W3_Spark_EdgeIIoTset.ipynb  # Réécriture du pipeline en PySpark / MLlib
├── modele_spark/               # Modèle Spark sauvegardé
├── create_index.py             # Création de l'index + mapping Elasticsearch
├── ingest.py                   # Ingestion du dataset brut (index iot-intrusion)
├── predict.py                  # Génération + ingestion des prédictions (index iot-predictions)
├── query.py                    # Requêtes / agrégations de vérification
├── docker-compose.yml          # Elasticsearch + Kibana en une commande
├── kibana-dashboards.ndjson    # Export des 2 dashboards Kibana
└── README.md
```

---

## ⚙️ Prérequis

- **Docker Desktop** (pour Elasticsearch & Kibana)
- **Python 3.x** avec : `pandas`, `numpy`, `scikit-learn`, `elasticsearch==8.15.0`

```bash
pip install pandas numpy scikit-learn "elasticsearch==8.15.0"
```

---

## 🚀 Installation & exécution

### 1. Cloner le dépôt
```bash
git clone https://github.com/belsemj/big-data-edgeiiotset.git
cd big-data-edgeiiotset
```
Placer ensuite `ML-EdgeIIoT-dataset.csv` à la racine.

### 2. Lancer Elasticsearch + Kibana
```bash
docker compose up -d
```
- Elasticsearch : http://localhost:9200
- Kibana : http://localhost:5601 *(démarrage ~1-2 min)*

> Arrêter : `docker compose down` (les données restent dans le volume `es-data`).

### 3. Entraînement des modèles (W2 / W3)
Exécuter les notebooks `W2_EdgeIIoTset.ipynb` (scikit-learn) et `W3_Spark_EdgeIIoTset.ipynb` (PySpark).

### 4. Indexer le dataset (W4)
```bash
python create_index.py   # crée l'index iot-intrusion + mapping
python ingest.py         # ingère les 157 800 flux
python query.py          # (optionnel) vérifie via des agrégations
```

### 5. Générer et indexer les prédictions
```bash
python predict.py        # entraîne le RF, prédit, crée l'index iot-predictions
```

### 6. Importer les dashboards Kibana (W5–W7)
Dans Kibana → **Stack Management → Saved Objects** → **Import** → sélectionner `kibana-dashboards.ndjson`.

Cela recrée automatiquement les **2 dashboards**, toutes leurs visualisations et les Data Views `iot-intrusion` / `iot-predictions`.

> ⚠️ Les index doivent déjà exister (étapes 4 et 5 effectuées) pour que les dashboards affichent des données.

---

## 📊 Dashboards

### Dashboard 1 — « Détection d'intrusion IoT — Edge-IIoTset »
*Source : `iot-intrusion` — descriptif du trafic réseau.*

| Visualisation | Type |
|---|---|
| Répartition par type d'attaque | Barres |
| Normal vs Attaque | Camembert |
| Flux analysés (Normal / Attaque) | KPI |
| Détail par type d'attaque | Tableau |
| Trafic dans le temps | Courbe |

### Dashboard 2 — « Performance de détection — Random Forest »
*Source : `iot-predictions` — évaluation du modèle sur le jeu de test.*

| Visualisation | Type |
|---|---|
| Matrice de confusion | Heatmap |
| Taux de détection (92,87 %) | KPI |
| Attaques manquées (0) | KPI |
| Détection par type | Tableau |

---

## 📈 Résultats

**Comparaison des modèles (scikit-learn, split 60/40) :**

| Modèle | Accuracy | F1 (weighted) |
|---|---|---|
| Régression Logistique | 0,768 | 0,766 |
| Arbre de décision | 0,926 | 0,926 |
| **Random Forest** | **0,929** | **0,929** |

**Analyse (Random Forest) :**
- **Diagonale nette** sur la matrice de confusion → classes bien séparées.
- **Détection parfaite** (~100 %) : Normal, DDoS_UDP/ICMP/TCP, MITM.
- **Confusions principales** entre attaques web proches : Password, Uploading, SQL_injection, XSS, Backdoor (précision ~77–88 %).
- **0 attaque manquée** : aucune attaque classée comme trafic normal (recall binaire parfait).

---

## 🧰 Stack technique

`Python` · `pandas` · `scikit-learn` · `PySpark / MLlib` · `Elasticsearch 8.15` · `Kibana 8.15` · `Docker`

---

## 👥 Auteurs

Projet réalisé dans le cadre du module **Big Data** — 3TEL, ENIT.

- **Belsem** — [@belsemj](https://github.com/belsemj)
- **Amira Ferchichi** — [@Amira-ferchichi-9](https://github.com/Amira-ferchichi-9)
