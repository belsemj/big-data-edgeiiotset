"""Application interactive de détection d'intrusions IoT (projet Big Data, ENIT).

Quatre onglets : simulation en direct, test d'un flux, analyse d'un fichier, performance.
Lancement sans Docker, depuis la racine du projet :  streamlit run app/app.py
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import detecteur
import envoi_elastic

BLEU, ROSE, VIOLET = "#0EA5E9", "#EC4899", "#A855F7"   # normal, attaque, neutre
TEXTE, DISCRET, FOND, TRAIT = "#F1EBFB", "#B9A9D6", "#170B26", "#43305F"
TYPES = list(detecteur.DESCRIPTIONS)
ATTAQUES = [t for t in TYPES if t != "Normal"]

# Pour chaque scénario : part d'attaques et types tirés au hasard.
SCENARIOS = {
    "Trafic mixte": (0.5, ATTAQUES),
    "Trafic normal": (0.0, ATTAQUES),
    "DDoS": (0.8, detecteur.FAMILLES["DDoS"]),
    "Reconnaissance": (0.6, detecteur.FAMILLES["Reconnaissance"]),
    "Injection": (0.6, detecteur.FAMILLES["Injection"]),
    "Malware": (0.6, detecteur.FAMILLES["Malware"]),
}
DRAPEAUX = {0: "Aucun", 2: "SYN", 16: "ACK", 18: "SYN + ACK", 24: "PSH + ACK",
            17: "FIN + ACK", 25: "FIN + PSH + ACK", 4: "RST", 20: "RST + ACK"}
CHAMPS_MODIFIABLES = {
    "tcp.flags": "Drapeaux TCP",
    "tcp.len": "Données TCP (octets)",
    "tcp.seq": "Numéro de séquence TCP",
    "tcp.ack": "Numéro d'acquittement TCP",
    "tcp.checksum": "Somme de contrôle TCP",
    "udp.stream": "Numéro du flux UDP",
    "icmp.seq_le": "Séquence ICMP (ping)",
    "icmp.checksum": "Somme de contrôle ICMP",
    "http.request.method": "Méthode HTTP",
    "http.content_length": "Contenu HTTP (octets)",
}

st.set_page_config(page_title="Détection d'intrusions IoT", page_icon="🛡️", layout="wide")
st.markdown(f"""<style>
[data-testid="stMainBlockContainer"] {{padding-top: 2.2rem; max-width: 1280px;}}
[data-testid="stMetricValue"] {{font-variant-numeric: tabular-nums;}}
.st-key-verdict_attaque, .st-key-verdict_normal {{border-radius: 10px; padding: 1.1rem 1.3rem;}}
.st-key-verdict_attaque {{background: {ROSE}2E;}}
.st-key-verdict_normal {{background: {BLEU}2E;}}
</style>""", unsafe_allow_html=True)


# ---------- Ressources chargées une seule fois ----------

@st.cache_resource(show_spinner="Chargement du modèle...")
def modele():
    return detecteur.charger()


@st.cache_data
def exemples():
    """Flux de test jamais vus par le modèle pendant l'entraînement."""
    return pd.read_csv(detecteur.DOSSIER_MODELE / "exemples.csv.gz")


@st.cache_data
def metriques():
    return json.loads((detecteur.DOSSIER_MODELE / "metriques.json").read_text(encoding="utf-8"))


@st.cache_resource
def client_elastic():
    return envoi_elastic.creer_client()


@st.cache_data(ttl=15, show_spinner=False)
def elastic_connecte():
    return envoi_elastic.connecte(client_elastic())


# ---------- Petits outils d'affichage ----------

def nombre(n):
    return f"{int(n):,}".replace(",", "\u202f")


def pourcent(partie, total=1, decimales=1):
    if not total:
        return "0\u202f%"
    return f"{100 * partie / total:.{decimales}f}".replace(".", ",") + "\u202f%"


def heure_locale():
    try:
        return datetime.now(ZoneInfo(st.context.timezone))
    except Exception:
        return datetime.now(ZoneInfo("Africa/Tunis"))


def barres(donnees, valeur, etiquette, couleur, hauteur=26, maximum=None):
    """Barres horizontales triées, avec la valeur écrite au bout."""
    base = alt.Chart(donnees).encode(
        y=alt.Y("type:N", sort=alt.EncodingSortField(valeur, order="descending"), title=None,
                axis=alt.Axis(labelLimit=190, ticks=False, domain=False, labelColor=TEXTE)),
        x=alt.X(f"{valeur}:Q", axis=None,
                scale=alt.Scale(domain=[0, maximum or max(donnees[valeur].max() * 1.18, 1e-9)])),
    )
    marques = base.mark_bar(size=16, cornerRadiusEnd=4).encode(
        color=couleur, tooltip=[alt.Tooltip("type:N", title="Type"),
                                alt.Tooltip(f"{etiquette}:N", title="Valeur")])
    textes = base.mark_text(align="left", dx=6, color=TEXTE).encode(text=f"{etiquette}:N")
    return (marques + textes).properties(height=alt.Step(hauteur)).configure_view(strokeWidth=0)


BARRE = {"format": "%.0f\u202f%%", "min_value": 0, "max_value": 100}   # barres dans les tableaux
COULEUR_TYPE = alt.condition("datum.type == 'Normal'", alt.value(BLEU), alt.value(ROSE))


# ---------- Onglet 1 : simulation en direct ----------

def remettre_a_zero():
    st.session_state.simulation = {
        "en_cours": False, "flux": 0, "attaques": 0, "alertes": 0, "Correct": 0,
        "Mauvais type": 0, "Attaque manquée": 0, "Fausse alerte": 0,
        "par_type": {}, "journal": pd.DataFrame(), "envoyes": 0, "erreur": "",
    }


def basculer():
    st.session_state.simulation["en_cours"] = not st.session_state.simulation["en_cours"]


def tirer_lot(scenario, debit):
    """Tire des flux au hasard parmi les exemples, selon le scénario choisi."""
    hasard = np.random.default_rng()
    part, types = SCENARIOS[scenario]
    choisis = ["Normal" if hasard.random() >= part else hasard.choice(types) for _ in range(debit)]
    lignes = [hasard.choice(positions_par_type()[t]) for t in choisis]
    return exemples().iloc[lignes].reset_index(drop=True)


@st.cache_data
def positions_par_type():
    return {t: np.flatnonzero(exemples()["Attack_type"] == t) for t in TYPES}


def analyser_lot(etat, scenario, debit, envoi):
    flux = tirer_lot(scenario, debit)
    predit, confiance, _ = detecteur.predire(modele(), flux)
    lot = pd.DataFrame({
        "heure": heure_locale().strftime("%H:%M:%S"),
        "reel": flux["Attack_type"], "predit": predit, "confiance": confiance,
    })
    lot["resultat"] = [detecteur.qualifier(r, p) for r, p in zip(lot.reel, lot.predit)]

    etat["flux"] += len(lot)
    etat["attaques"] += int((lot.reel != "Normal").sum())
    etat["alertes"] += int((lot.predit != "Normal").sum())
    for resultat, n in lot.resultat.value_counts().items():
        etat[resultat] += int(n)
    for t, n in lot.predit[lot.predit != "Normal"].value_counts().items():
        etat["par_type"][t] = etat["par_type"].get(t, 0) + int(n)
    etat["journal"] = pd.concat([etat["journal"], lot], ignore_index=True).tail(300)

    if envoi:
        try:
            etat["envoyes"] += envoi_elastic.envoyer(client_elastic(), lot, scenario)
            etat["erreur"] = ""
        except Exception as e:
            etat["erreur"] = f"Envoi vers Elasticsearch impossible : {e}"


def bande_de_flux(journal, places=120):
    """Un trait par flux, le plus récent à droite. Sa hauteur est la confiance du modèle."""
    d = journal.tail(places).reset_index(drop=True)
    d["place"] = range(places - len(d), places)
    d["verdict"] = np.where(d.predit == "Normal", "Classé normal", "Classé attaque")
    axe_x = alt.X("place:O", axis=None, scale=alt.Scale(domain=list(range(places)), paddingInner=0.3))
    bulle = [alt.Tooltip("heure:N", title="Heure"), alt.Tooltip("predit:N", title="Réponse du modèle"),
             alt.Tooltip("confiance:Q", title="Confiance", format=".0%"),
             alt.Tooltip("reel:N", title="Type réel"), alt.Tooltip("resultat:N", title="Résultat")]
    traits = alt.Chart(d).mark_bar(cornerRadiusEnd=2).encode(
        x=axe_x,
        y=alt.Y("confiance:Q", scale=alt.Scale(domain=[0, 1.12]), title="Confiance",
                axis=alt.Axis(values=[0, 0.5, 1], format="%", gridColor=TRAIT, domain=False,
                              ticks=False, labelColor=DISCRET, titleColor=DISCRET)),
        color=alt.Color("verdict:N", title=None,
                        scale=alt.Scale(domain=["Classé normal", "Classé attaque"], range=[BLEU, ROSE]),
                        legend=alt.Legend(orient="top", labelColor=TEXTE, symbolType="square")),
        tooltip=bulle)
    fautes = d[d.resultat.isin(["Attaque manquée", "Fausse alerte"])]
    reperes = alt.Chart(fautes).mark_point(filled=True, size=55, color=TEXTE, opacity=1, yOffset=-9).encode(
        x=axe_x, y="confiance:Q", tooltip=bulle,
        shape=alt.Shape("resultat:N", title=None,
                        scale=alt.Scale(domain=["Attaque manquée", "Fausse alerte"],
                                        range=["triangle-down", "diamond"]),
                        legend=alt.Legend(orient="top", labelColor=TEXTE, symbolFillColor=TEXTE,
                                          symbolStrokeColor=TEXTE)))
    return (traits + reperes).properties(height=240).configure_view(strokeWidth=0)


def onglet_simulation():
    etat = st.session_state.simulation
    relie = elastic_connecte()

    scenario = st.segmented_control("Scénario", list(SCENARIOS), default="Trafic mixte",
                                    required=True, key="scenario")
    c1, c2, c3, c4 = st.columns([2.2, 1.1, 1.1, 1.9], vertical_alignment="bottom", gap="medium")
    debit = c1.slider("Flux par seconde", 1, 50, 10)
    c2.button("Mettre en pause" if etat["en_cours"] else "Démarrer", on_click=basculer,
              type="primary", width="stretch")
    c3.button("Remettre à zéro", on_click=remettre_a_zero, width="stretch")
    envoi = c4.toggle("Envoyer à Elasticsearch", value=True, disabled=not relie, key=f"envoi_{relie}",
                      help=f"Index {envoi_elastic.INDEX}, visible en direct dans Kibana."
                      if relie else "Elasticsearch n'est pas joignable depuis l'application.") and relie

    @st.fragment(run_every=1.0 if etat["en_cours"] else None)
    def direct():
        if etat["en_cours"]:
            analyser_lot(etat, scenario, debit, envoi)

        if not etat["flux"]:
            st.container(border=True).markdown(
                "Choisir un scénario, puis démarrer. Chaque seconde, des flux que le modèle n'a jamais "
                "vus arrivent au hasard et sont classés un par un.")
            return

        normaux = etat["flux"] - etat["attaques"]
        m = st.columns(5)
        m[0].metric("Flux analysés", nombre(etat["flux"]))
        m[1].metric("Alertes levées", nombre(etat["alertes"]))
        m[2].metric("Attaques manquées", nombre(etat["Attaque manquée"]),
                    help="Attaques classées comme trafic normal.")
        m[3].metric("Fausses alertes", nombre(etat["Fausse alerte"]),
                    help="Flux normaux classés comme attaque.")
        m[4].metric("Type exact trouvé", pourcent(etat["Correct"], etat["flux"]),
                    help="Part des flux dont le modèle trouve exactement le type.")

        st.altair_chart(bande_de_flux(etat["journal"]), key="bande")
        st.caption(f"{pourcent(etat['Attaque manquée'], etat['attaques'])} des attaques manquées, "
                   f"{pourcent(etat['Fausse alerte'], normaux)} des flux normaux signalés à tort."
                   + (f" {nombre(etat['envoyes'])} documents envoyés dans l'index "
                      f"{envoi_elastic.INDEX}." if etat["envoyes"] else ""))
        if etat["erreur"]:
            st.warning(etat["erreur"])

        gauche, droite = st.columns([1, 1.35], gap="large")
        with gauche:
            st.markdown("**Attaques annoncées par le modèle**")
            if etat["par_type"]:
                d = pd.DataFrame(sorted(etat["par_type"].items(), key=lambda v: -v[1]), columns=["type", "n"])
                d["texte"] = d.n.map(nombre)
                st.altair_chart(barres(d, "n", "texte", alt.value(ROSE)), key="par_type")
            else:
                st.caption("Aucune alerte pour le moment.")
        with droite:
            st.markdown("**Derniers flux**")
            st.dataframe(
                etat["journal"].iloc[::-1].head(12).assign(confiance=lambda d: 100 * d.confiance),
                hide_index=True, height="content",
                column_order=["heure", "predit", "confiance", "reel", "resultat"],
                column_config={
                    "heure": "Heure", "predit": "Réponse du modèle", "reel": "Type réel",
                    "resultat": "Résultat",
                    "confiance": st.column_config.ProgressColumn("Confiance", **BARRE)})

    direct()


# ---------- Onglet 2 : tester un flux ----------

def accorder_tcp(flux):
    """Les indicateurs TCP se déduisent des drapeaux : on les garde cohérents."""
    d = int(flux["tcp.flags"])
    flux["tcp.flags.ack"] = float(bool(d & 16))
    flux["tcp.connection.syn"] = float(d & 18 == 2)
    flux["tcp.connection.synack"] = float(d & 18 == 18)
    flux["tcp.connection.rst"] = float(bool(d & 4))
    flux["tcp.connection.fin"] = float(bool(d & 1))


def autre_flux():
    st.session_state.tirage += 1


def onglet_test():
    gauche, droite = st.columns([1.15, 1], gap="large")
    with gauche:
        a, b = st.columns([1.6, 1], vertical_alignment="bottom")
        choix = a.selectbox("Type de trafic à envoyer", TYPES, index=TYPES.index("DDoS_TCP"))
        b.button("Tirer un autre flux", on_click=autre_flux, width="stretch")

        lignes = positions_par_type()[choix]
        ligne = int(lignes[st.session_state.tirage % len(lignes)])
        origine = exemples().iloc[ligne]
        flux = origine.copy()

        st.caption("Modifier une valeur relance l'analyse.")
        colonnes = st.columns(2)
        for i, (champ, nom) in enumerate(CHAMPS_MODIFIABLES.items()):
            zone, cle = colonnes[i % 2], f"{champ}_{ligne}"
            if champ == "tcp.flags":
                options = list(DRAPEAUX)
                flux[champ] = float(zone.selectbox(nom, options, format_func=DRAPEAUX.get,
                                                   index=options.index(int(origine[champ])), key=cle))
            elif champ == "http.request.method":
                options = ["0", "GET", "POST", "OPTIONS", "TRACE"]
                flux[champ] = zone.selectbox(nom, options, index=options.index(str(origine[champ])),
                                             format_func=lambda v: "Aucune" if v == "0" else v, key=cle)
            else:
                flux[champ] = float(zone.number_input(nom, min_value=0, value=int(origine[champ]),
                                                      step=1, key=cle))
        accorder_tcp(flux)
        modifies = [c for c in CHAMPS_MODIFIABLES if str(flux[c]) != str(origine[c])]

    un_flux = flux.to_frame().T
    predit, confiance, probas = detecteur.predire(modele(), un_flux)
    predit, confiance = predit.iloc[0], confiance.iloc[0]

    with droite:
        normal = predit == "Normal"
        with st.container(key="verdict_normal" if normal else "verdict_attaque"):
            st.markdown(f"{'Trafic normal' if normal else 'Attaque détectée'}, "
                        f"confiance {pourcent(confiance, decimales=0)}")
            st.markdown(f"## {predit}")
            st.markdown(detecteur.DESCRIPTIONS[predit])
        if modifies:
            st.markdown(f"Flux modifié à partir d'un exemple **{choix}** "
                        f"({len(modifies)} valeur{'s' if len(modifies) > 1 else ''} changée"
                        f"{'s' if len(modifies) > 1 else ''}).")
        else:
            st.markdown(f"Type réel : **{choix}**. "
                        + {"Correct": "Le modèle a raison.",
                           "Mauvais type": "Le modèle voit une attaque, mais se trompe de type.",
                           "Attaque manquée": "Le modèle a manqué cette attaque.",
                           "Fausse alerte": "C'est une fausse alerte."}[detecteur.qualifier(choix, predit)])
        st.markdown("**Hypothèses les plus probables**")
        d = probas.iloc[0].sort_values(ascending=False).head(5).rename_axis("type").reset_index(name="p")
        d = d[d.p >= 0.005]
        d["texte"] = d.p.map(lambda v: pourcent(v, decimales=0))
        st.altair_chart(barres(d, "p", "texte", COULEUR_TYPE, hauteur=30, maximum=1.15), key="hypotheses")
        with st.expander("Voir les 46 variables de ce flux"):
            st.dataframe(pd.DataFrame({"Variable": detecteur.COLONNES,
                                       "Valeur": [str(flux[c]) for c in detecteur.COLONNES]}),
                         hide_index=True, height=280)


# ---------- Onglet 3 : analyser un fichier ----------

@st.cache_data
def fichier_exemple():
    return exemples().sample(300, random_state=7).to_csv(index=False).encode("utf-8")


@st.cache_data(show_spinner="Analyse en cours...", max_entries=3)
def analyser_fichier(fichier):
    flux = pd.read_csv(fichier, low_memory=False)
    predit, confiance, _ = detecteur.predire(modele(), flux)
    resultat = pd.DataFrame({"ligne": np.arange(1, len(flux) + 1), "type_predit": predit.values,
                             "confiance": confiance.round(4).values})
    reel = next((c for c in ("Attack_type", "attack_type") if c in flux.columns), None)
    if reel:
        resultat["type_reel"] = flux[reel].astype(str).values
        resultat["resultat"] = [detecteur.qualifier(r, p)
                                for r, p in zip(resultat.type_reel, resultat.type_predit)]
    return resultat


def onglet_fichier():
    a, b = st.columns([2.4, 1], vertical_alignment="center", gap="large")
    fichier = a.file_uploader("Fichier CSV au format Edge-IIoTset", type="csv")
    b.download_button("Télécharger un fichier d'exemple", fichier_exemple(),
                      "flux_exemple.csv", "text/csv", width="stretch")
    b.caption("300 flux de test, à renvoyer dans la zone de gauche.")
    if fichier is None:
        return
    try:
        r = analyser_fichier(fichier)
    except ValueError as e:
        st.error(f"Ce fichier ne peut pas être analysé. {e}")
        return
    except Exception as e:
        st.error(f"Ce fichier n'est pas un CSV lisible : {e}")
        return

    alertes = int((r.type_predit != "Normal").sum())
    m = st.columns(5)
    m[0].metric("Flux analysés", nombre(len(r)))
    m[1].metric("Alertes levées", nombre(alertes))
    if "resultat" in r:
        m[2].metric("Attaques manquées", nombre((r.resultat == "Attaque manquée").sum()))
        m[3].metric("Fausses alertes", nombre((r.resultat == "Fausse alerte").sum()))
        m[4].metric("Type exact trouvé", pourcent((r.resultat == "Correct").sum(), len(r)))
        st.caption("Ce score est trop optimiste si le fichier contient des flux qui ont servi à "
                   "l'entraînement. C'est le cas du dataset complet.")

    gauche, droite = st.columns([1, 1.35], gap="large")
    with gauche:
        st.markdown("**Réponses du modèle**")
        d = r.type_predit.value_counts().rename_axis("type").reset_index(name="n")
        d["texte"] = d.n.map(nombre)
        st.altair_chart(barres(d, "n", "texte", COULEUR_TYPE), key="types_fichier")
    with droite:
        st.markdown("**Détail**" + (" des 1\u202f000 premières lignes" if len(r) > 1000 else ""))
        st.dataframe(r.head(1000).assign(confiance=lambda d: 100 * d.confiance),
                     hide_index=True, height=420, column_config={
            "ligne": "Ligne", "type_predit": "Réponse du modèle", "type_reel": "Type réel",
            "resultat": "Résultat", "confiance": st.column_config.ProgressColumn("Confiance", **BARRE)})
        st.download_button("Télécharger les résultats", r.to_csv(index=False).encode("utf-8"),
                           "resultats_detection.csv", "text/csv")


# ---------- Onglet 4 : performance ----------

def onglet_performance():
    m = metriques()
    st.markdown(f"Résultats sur {nombre(m['flux_test'])} flux de test, jamais vus pendant l'entraînement.")
    c = st.columns(4)
    c[0].metric("Attaques détectées", pourcent(m["attaques"] - m["attaques_manquees"], m["attaques"]),
                help="Attaques signalées, même si le type annoncé n'est pas le bon.")
    c[0].caption("tous types confondus")
    c[1].metric("Attaques manquées", nombre(m["attaques_manquees"]))
    c[1].caption(f"sur {nombre(m['attaques'])} attaques")
    c[2].metric("Fausses alertes", nombre(m["fausses_alertes"]))
    c[2].caption(f"sur {nombre(m['normaux'])} flux normaux")
    c[3].metric("Type exact trouvé", pourcent(m["accuracy"]), help="C'est l'accuracy sur 15 classes.")
    c[3].caption("parmi 15 types")

    ordre = [t for t in TYPES if t in m["classes"]]
    lignes = []
    for i, reel in enumerate(m["classes"]):
        for j, predit in enumerate(m["classes"]):
            n = m["confusion"][i][j]
            part = n / m["nombre"][i]
            lignes.append((reel, predit, n, part, pourcent(part), pourcent(part, decimales=0) if part >= 0.02 else ""))
    d = pd.DataFrame(lignes, columns=["reel", "predit", "n", "part", "texte", "court"])

    st.markdown("**Matrice de confusion**")
    st.caption("Chaque ligne est un type réel. Les pourcentages d'une ligne font 100\u202f%. "
               "La diagonale contient les bonnes réponses.")
    base = alt.Chart(d).encode(
        x=alt.X("predit:N", sort=ordre, title="Réponse du modèle",
                axis=alt.Axis(labelAngle=-40, labelOverlap=False, orient="top", ticks=False, domain=False,
                              labelLimit=160, labelColor=TEXTE, titleColor=DISCRET)),
        y=alt.Y("reel:N", sort=ordre, title="Type réel",
                axis=alt.Axis(labelOverlap=False, labelFlush=False, ticks=False, domain=False, labelLimit=170,
                              labelColor=TEXTE, titleColor=DISCRET)))
    cases = base.mark_rect(stroke=FOND, strokeWidth=2).encode(
        color=alt.Color("part:Q", legend=None, scale=alt.Scale(domain=[0, 1], range=["#24143A", "#C084FC"])),
        tooltip=[alt.Tooltip("reel:N", title="Type réel"), alt.Tooltip("predit:N", title="Réponse du modèle"),
                 alt.Tooltip("n:Q", title="Flux", format=","), alt.Tooltip("texte:N", title="Part de la ligne")])
    textes = base.mark_text(fontSize=11).encode(
        text="court:N", color=alt.condition("datum.part > 0.8", alt.value(FOND), alt.value(TEXTE)))
    st.altair_chart((cases + textes).properties(height=640).configure_view(strokeWidth=0), key="confusion")

    st.markdown("**Détail par type**")
    detail = pd.DataFrame({"type": m["classes"], "nombre": m["nombre"],
                           "rappel": [100 * v for v in m["rappel"]],
                           "precision": [100 * v for v in m["precision"]]})
    detail = detail.set_index("type").loc[ordre].reset_index()
    st.dataframe(detail, hide_index=True, height="content", column_config={
        "type": "Type réel", "nombre": st.column_config.NumberColumn("Flux de test", format="localized"),
        "rappel": st.column_config.ProgressColumn("Rappel", help="Part des flux de ce type bien reconnus.", **BARRE),
        "precision": st.column_config.ProgressColumn(
            "Précision", help="Quand le modèle annonce ce type, part des fois où il a raison.", **BARRE)})

    with st.expander("Pourquoi ce score est plus bas que celui du notebook W2 (92,87\u202f%)"):
        st.markdown(
            "Dans le fichier d'origine, le même zéro est écrit de deux façons, « 0 » ou « 0.0 », "
            "et cette écriture dépend du type de trafic. Le modèle du notebook s'en servait pour deviner "
            "la classe. Ce n'est pas un signal réseau : c'est un défaut du fichier.\n\n"
            "Le modèle de cette application est entraîné avec une seule écriture du zéro. Son score est "
            "plus bas, mais il mesure une vraie détection. Le script `app/verifier_zeros.py` refait "
            "la comparaison.")


# ---------- Page ----------

if "simulation" not in st.session_state:
    remettre_a_zero()
st.session_state.setdefault("tirage", 0)

titre, etat_systeme = st.columns([3, 1.15], vertical_alignment="bottom")
titre.title("Détection d'intrusions IoT")
titre.markdown("Le modèle lit un flux réseau et le classe : trafic normal, ou l'un des 14 types d'attaque.")
with etat_systeme:
    if elastic_connecte():
        st.badge("Elasticsearch connecté", icon=":material/check_circle:", color="green")
        st.link_button("Ouvrir le tableau de bord Kibana", envoi_elastic.TABLEAU_DE_BORD, width="stretch")
    else:
        st.badge("Elasticsearch non connecté", icon=":material/cloud_off:", color="gray")

direct, test, fichier, performance = st.tabs(
    ["Simulation en direct", "Tester un flux", "Analyser un fichier", "Performance"])
with direct:
    onglet_simulation()
with test:
    onglet_test()
with fichier:
    onglet_fichier()
with performance:
    onglet_performance()
