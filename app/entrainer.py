"""Entraîne le modèle de l'application et l'enregistre dans app/modele.

Même forêt aléatoire et même découpage 60 / 40 que le notebook W2.
Deux différences :
  1. les zéros sont écrits d'une seule façon (voir detecteur.preparer) ;
  2. pas de normalisation : une forêt aléatoire n'en a pas besoin, et elle
     écrase ici les petites valeurs à côté des très grands numéros TCP.

Lancement, depuis la racine du projet :  python app/entrainer.py
"""

import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from detecteur import COLONNES, DOSSIER_MODELE, NUMERIQUES, TEXTES, preparer

CSV = Path(__file__).resolve().parent.parent / "ML-EdgeIIoT-dataset.csv"
EXEMPLES_PAR_TYPE = 400

# --- 1. Chargement et nettoyage, comme dans W2 ---
print("Lecture de", CSV.name)
df = pd.read_csv(CSV, low_memory=False)[COLONNES + ["Attack_type"]]
df = df.dropna().drop_duplicates()
df = df.sample(frac=1, random_state=42).reset_index(drop=True)
X, y = preparer(df), df["Attack_type"].astype(str)

# --- 2. Même découpage que W2 : les flux de test ne servent jamais à l'entraînement ---
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.4, random_state=42, stratify=y)

# --- 3. Entraînement ---
print("Entraînement sur", len(X_train), "flux...")
modele = Pipeline([
    ("colonnes", ColumnTransformer([
        ("nombres", "passthrough", NUMERIQUES),
        ("textes", OneHotEncoder(handle_unknown="ignore", sparse_output=False), TEXTES),
    ])),
    ("foret", RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)),
])
modele.fit(X_train, y_train)

# --- 4. Évaluation sur les flux de test ---
pred = modele.predict(X_test)
classes = [str(c) for c in modele.classes_]
precision, rappel, _, nombre = precision_recall_fscore_support(
    y_test, pred, labels=classes, zero_division=0)
attaque, alerte = (y_test != "Normal").to_numpy(), pred != "Normal"
metriques = {
    "date": date.today().isoformat(),
    "scikit_learn": sklearn.__version__,
    "flux_entrainement": len(X_train),
    "flux_test": len(X_test),
    "accuracy": float(accuracy_score(y_test, pred)),
    "f1_pondere": float(f1_score(y_test, pred, average="weighted")),
    "f1_macro": float(f1_score(y_test, pred, average="macro")),
    "attaques": int(attaque.sum()),
    "attaques_manquees": int((attaque & ~alerte).sum()),
    "normaux": int((~attaque).sum()),
    "fausses_alertes": int((~attaque & alerte).sum()),
    "classes": classes,
    "precision": [float(v) for v in precision],
    "rappel": [float(v) for v in rappel],
    "nombre": [int(v) for v in nombre],
    "confusion": confusion_matrix(y_test, pred, labels=classes).tolist(),
}
print("Bonnes réponses   :", round(100 * metriques["accuracy"], 2), "%")
print("Attaques manquées :", metriques["attaques_manquees"], "sur", metriques["attaques"])
print("Fausses alertes   :", metriques["fausses_alertes"], "sur", metriques["normaux"])

# --- 5. Enregistrement ---
DOSSIER_MODELE.mkdir(exist_ok=True)
joblib.dump(modele, DOSSIER_MODELE / "modele.joblib", compress=("lzma", 3))
(DOSSIER_MODELE / "metriques.json").write_text(
    json.dumps(metriques, ensure_ascii=False, indent=1), encoding="utf-8")

# Flux de test gardés pour les démonstrations : le modèle ne les a jamais vus.
exemples = X_test.assign(Attack_type=y_test).groupby("Attack_type").head(EXEMPLES_PAR_TYPE)
exemples.to_csv(DOSSIER_MODELE / "exemples.csv.gz", index=False)
print("Modèle enregistré :",
      round((DOSSIER_MODELE / "modele.joblib").stat().st_size / 1e6, 1), "Mo,",
      len(exemples), "flux d'exemple")
