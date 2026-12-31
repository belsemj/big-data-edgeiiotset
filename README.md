# 🛡️ Détection d'intrusion IoT — Edge-IIoTset

> Projet du module **Big Data** (3TEL — ENIT) : détection d'intrusion sur réseaux IoT/IIoT à partir du dataset **Edge-IIoTset**, du pipeline Machine Learning jusqu'à la visualisation temps réel dans **Kibana**.

---

## 🎯 Objectif

Construire une chaîne complète de **détection d'intrusion** :
1. Entraîner des modèles de classification du type d'attaque réseau (scikit-learn puis PySpark).
2. Stocker les données et les prédictions dans **Elasticsearch**.
3. Visualiser le trafic et la **performance de détection** dans deux dashboards **Kibana**.
4. Déployer le modèle dans une **application web interactive**, reliée à Elasticsearch et Kibana.

**Résultat clé :** après correction d'un défaut du dataset, le Random Forest détecte **97,3 % des attaques** et trouve le type exact dans **87,4 %** des cas, sur 15 classes. Le notebook W2 affichait 92,87 % avant cette correction (voir [Résultats](#-résultats)).

---

## 📂 Dataset — Edge-IIoTset

- **Fichier :** `ML-EdgeIIoT-dataset.csv` (version ML-ready)
- **Volume :** 157 800 flux × 63 features
- **Cible :** `Attack_type` — **15 classes** (trafic *Normal* + 14 types d'attaques)
- **Catégories d'attaques :** DDoS (UDP/ICMP/TCP/HTTP), Ransomware, SQL_injection, Uploading, Backdoor, Vulnerability_scanner, Port_Scanning, XSS, Password, MITM, Fingerprinting

> Le CSV (82 Mo) est inclus dans le dépôt.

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
├── app/                        # Application web interactive (Streamlit)
│   ├── app.py                  #   Les cinq pages de l'application
│   ├── interface.py            #   Chargement des scènes animées
│   ├── composants/             #   Scènes animées (JavaScript) et style (CSS)
│   ├── static/                 #   Polices Overpass
│   ├── .streamlit/             #   Couleurs et réglages de Streamlit
│   ├── detecteur.py            #   Préparation des flux et prédiction
│   ├── entrainer.py            #   Entraînement du modèle de l'application
│   ├── envoi_elastic.py        #   Envoi des prédictions vers Elasticsearch
│   ├── verifier_zeros.py       #   Preuve du défaut du dataset (voir Résultats)
│   ├── modele/                 #   Modèle entraîné, métriques, flux d'exemple
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml          # Elasticsearch, Kibana et application
├── kibana-dashboards.ndjson    # Export des 2 dashboards Kibana
├── kibana-live.ndjson          # Dashboard « Détection en direct »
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

### 2. Lancer Elasticsearch, Kibana et l'application
```bash
docker compose up -d --build
```
- Application : http://localhost:8501
- Elasticsearch : http://localhost:9200
- Kibana : http://localhost:5601 *(démarrage ~1-2 min)*

> Lancer seulement l'application : `docker compose up -d --build app`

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

Importer de la même façon `kibana-live.ndjson` pour le dashboard « Détection en direct », alimenté par l'application.

---

## 🖥️ Application interactive

L'application a le même style que la présentation : une ligne de métro. Un message est un voyageur, ses 46 variables sont son ticket, et le modèle est le contrôleur.

| Page | Ce qu'on y fait |
|---|---|
| Départ | Découvrir l'idée de l'application et lancer des intrus sur le réseau. |
| En direct | Choisir un scénario (DDoS, injection, malware...) et une vitesse. De vrais messages de test arrivent, le modèle les laisse passer ou les arrête, et les résultats partent dans l'index `iot-live`. |
| À vous | Jouer contre le modèle : 6 tickets à laisser passer ou à arrêter. |
| Tester | Modifier les valeurs d'un vrai message et voir le vote des 100 arbres changer, ou envoyer un CSV au format Edge-IIoTset et télécharger les réponses. |
| Résultats | Voir les erreurs du modèle type par type, la matrice de confusion et le détail. |

L'application marche aussi sans Elasticsearch : elle garde alors les résultats pour elle.

**Sans Docker**
```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

**Mise en ligne gratuite (Streamlit Community Cloud)**
1. Pousser le dépôt sur GitHub.
2. Sur [share.streamlit.io](https://share.streamlit.io), se connecter avec GitHub, puis cliquer sur « Create app ».
3. Choisir le dépôt, la branche `main` et le fichier `app/app.py`, puis déployer.
4. Ensuite, chaque `git push` met le site à jour. Si le dossier `app/.streamlit` a changé, cliquer aussi sur « Reboot app » dans le menu « Manage app ».

**Réentraîner le modèle** (avec les mêmes versions que l'application)
```bash
docker compose run --rm -v "${PWD}:/projet" -w /projet app python app/entrainer.py
docker compose up -d --build app
```

---

## 📊 Dashboards

### Dashboard 1 — « Détection d'intrusion IoT — Edge-IIoTset »
*Source : `iot-intrusion` — descriptif du trafic réseau.*

| Visualisation | Type |
|---|---|
| Répartition par type d'attaque | Camembert |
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

**Comparaison des modèles du notebook W2 (scikit-learn, split 60/40) :**

| Modèle | Accuracy | F1 (weighted) |
|---|---|---|
| Régression Logistique | 0,768 | 0,766 |
| Arbre de décision | 0,926 | 0,926 |
| **Random Forest** | **0,929** | **0,929** |

**Un défaut du dataset gonfle ces scores.** Dans 7 colonnes texte, le même zéro est écrit `0` ou `0.0`, et cette écriture dépend du type de trafic. Le modèle s'en sert pour deviner la classe. Le script `app/verifier_zeros.py` le montre sur les mêmes 60 879 flux de test :

| Random Forest | Type exact trouvé | Attaques manquées |
|---|---|---|
| Modèle W2, fichier d'origine | 92,87 % | 0 sur 51 238 |
| Modèle W2, tous les zéros écrits `0` | 15,84 % | 51 238 sur 51 238 |
| **Modèle corrigé (application)** | **87,40 %** | **1 381 sur 51 238 (2,7 %)** |

Le modèle corrigé lève aussi une fausse alerte sur 11,1 % des flux normaux.

**Analyse du modèle corrigé :**
- **Très bien reconnus** (95 % et plus) : DDoS UDP, ICMP et TCP, MITM, Port_Scanning, Vulnerability_scanner.
- **Plus difficiles** : Uploading, Fingerprinting, DDoS_HTTP, SQL_injection, Password et XSS (65 à 79 %). Le modèle les confond surtout entre elles, et parfois avec le trafic normal.

---

## 🧰 Stack technique

`Python` · `pandas` · `scikit-learn` · `PySpark / MLlib` · `Elasticsearch 8.15` · `Kibana 8.15` · `Streamlit` · `Docker`

---

## 👥 Auteurs

Projet réalisé dans le cadre du module **Big Data** — 3TEL, ENIT.

- **Belsem** — [@belsemj](https://github.com/belsemj)
- **Amira Ferchichi** — [@Amira-ferchichi-9](https://github.com/Amira-ferchichi-9)
