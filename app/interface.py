"""Scènes animées de l'application, dans le style de la présentation (le métro).

Chaque scène est un composant Streamlit : Python envoie les données, et le fichier
JavaScript du dossier composants/ les dessine. Aucun calcul du modèle n'est fait ici.
"""

from pathlib import Path

import streamlit as st

DOSSIER = Path(__file__).resolve().parent / "composants"


def _lire(nom):
    return (DOSSIER / nom).read_text(encoding="utf-8")


def _scene(nom):
    return st.components.v2.component(
        f"metro_{nom}", css=_lire("style.css"), js=_lire("commun.js") + _lire(f"{nom}.js"))


ligne = _scene("ligne")          # le menu : une ligne de métro
depart = _scene("depart")        # la page de départ et son réseau
controle = _scene("controle")    # le contrôle en direct
jeu = _scene("jeu")              # à vous de contrôler
verdict = _scene("verdict")      # la réponse à un message et le vote des arbres
bilan = _scene("bilan")          # les compteurs d'un fichier
resultats = _scene("resultats")  # les chiffres et le plan des erreurs


def habiller():
    """Applique la charte aux boutons, aux listes et aux champs de Streamlit."""
    st.html(f"<style>{_lire('page.css')}</style>")
