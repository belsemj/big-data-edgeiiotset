"""Montre l'effet des deux écritures du zéro ("0" et "0.0") sur le modèle du notebook W2.

Lancement, depuis la racine du projet :  python app/verifier_zeros.py
"""

import json
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from detecteur import COLONNES, DOSSIER_MODELE, TEXTES

CSV = Path(__file__).resolve().parent.parent / "ML-EdgeIIoT-dataset.csv"

df = pd.read_csv(CSV, low_memory=False)[COLONNES + ["Attack_type"]].dropna().drop_duplicates()
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

print("1. Écriture du zéro dans la colonne http.referer, par type de trafic\n")
zeros = df[df["http.referer"].isin(["0", "0.0"])]
print(pd.crosstab(zeros["Attack_type"], zeros["http.referer"]).to_string())

# Modèle du notebook W2, sans rien changer.
X, y = df[COLONNES], df["Attack_type"].astype(str)
encode = pd.get_dummies(X, columns=TEXTES)
i_train, i_test = train_test_split(df.index, test_size=0.4, random_state=42, stratify=y)
norme = StandardScaler().fit(encode.loc[i_train])
foret = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
foret.fit(norme.transform(encode.loc[i_train]), y[i_train])


def resultat(nom, flux):
    colonnes = pd.get_dummies(flux, columns=TEXTES).reindex(columns=encode.columns, fill_value=0)
    pred = foret.predict(norme.transform(colonnes))
    vrai = y[i_test].to_numpy()
    manquees = int(((vrai != "Normal") & (pred == "Normal")).sum())
    print(f"{nom:<52} {100 * (pred == vrai).mean():6.2f} %   {manquees:>6} attaques manquées")


print("\n2. Les mêmes flux de test, avec trois écritures du zéro\n")
test = X.loc[i_test]
resultat("Modèle W2, fichier d'origine", test)
resultat('Modèle W2, tous les zéros écrits "0"',
         test.assign(**{c: test[c].replace({"0.0": "0"}) for c in TEXTES}))
resultat('Modèle W2, tous les zéros écrits "0.0"',
         test.assign(**{c: test[c].replace({"0": "0.0"}) for c in TEXTES}))

m = json.loads((DOSSIER_MODELE / "metriques.json").read_text(encoding="utf-8"))
print(f"{'Modèle corrigé (application)':<52} {100 * m['accuracy']:6.2f} %   "
      f"{m['attaques_manquees']:>6} attaques manquées")
