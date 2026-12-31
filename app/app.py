"""Application interactive de détection d'intrusions IoT (projet Big Data, ENIT).

Cinq pages, comme les arrêts d'une ligne de métro : Départ, En direct, À vous, Tester, Résultats.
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
import interface

ENCRE, BLEU, ROUGE = "#15171C", "#1749B8", "#E2341D"   # texte, trafic normal, attaque
PAGES = ["Départ", "En direct", "À vous", "Tester", "Résultats"]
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
VITESSES = {"Lente": 2, "Normale": 5, "Rapide": 12}   # messages par seconde
DRAPEAUX = {0: "Aucun", 2: "SYN", 16: "ACK", 18: "SYN + ACK", 24: "PSH + ACK",
            17: "FIN + ACK", 25: "FIN + PSH + ACK", 4: "RST", 20: "RST + ACK"}
CHAMPS_MODIFIABLES = {
    "tcp.flags": "Drapeaux TCP",
    "tcp.len": "Données TCP (octets)",
    "tcp.seq": "Numéro de séquence TCP",
    "tcp.ack": "Numéro de réponse TCP",
    "tcp.checksum": "Somme de contrôle TCP",
    "udp.stream": "Numéro du flux UDP",
    "icmp.seq_le": "Numéro du ping (ICMP)",
    "icmp.checksum": "Somme de contrôle ICMP",
    "http.request.method": "Requête web (HTTP)",
    "http.content_length": "Contenu web (octets)",
}
COMPTEURS = {"Attaque manquée": 2, "Fausse alerte": 3}

st.set_page_config(page_title="Prochain arrêt : l'intrus", page_icon="🚇", layout="wide")
interface.habiller()
etat = st.session_state


# ---------- Ressources chargées une seule fois ----------

@st.cache_resource(show_spinner="Le contrôleur arrive...")
def modele():
    return detecteur.charger()


@st.cache_data
def exemples():
    """Messages de test jamais vus par le modèle pendant l'entraînement."""
    return pd.read_csv(detecteur.DOSSIER_MODELE / "exemples.csv.gz")


@st.cache_data
def positions_par_type():
    return {t: np.flatnonzero(exemples()["Attack_type"] == t) for t in TYPES}


@st.cache_data
def metriques():
    return json.loads((detecteur.DOSSIER_MODELE / "metriques.json").read_text(encoding="utf-8"))


@st.cache_resource
def client_elastic():
    return envoi_elastic.creer_client()


@st.cache_data(ttl=15, show_spinner=False)
def elastic_connecte():
    return envoi_elastic.connecte(client_elastic())


# ---------- Petits outils ----------

def nombre(n):
    return f"{int(n):,}".replace(",", "\u00a0")


def pourcent(partie, total=1, decimales=1):
    if not total:
        return "0\u00a0%"
    return f"{100 * partie / total:.{decimales}f}".replace(".", ",") + "\u00a0%"


def heure_locale():
    try:
        return datetime.now(ZoneInfo(st.context.timezone))
    except Exception:
        return datetime.now(ZoneInfo("Africa/Tunis"))


BARRE = {"format": "%.0f\u00a0%%", "min_value": 0, "max_value": 100}   # barres dans les tableaux


# ---------- En direct ----------

def remettre_a_zero():
    etat.simulation = {
        "en_cours": False, "tour": 0, "totaux": [0, 0, 0, 0],   # messages, arrêtées, manquées, fausses alertes
        "par_type": {}, "derniers": [], "envoyes": 0, "erreur": "",
    }


def tirer_lot(scenario, debit):
    """Tire des messages au hasard parmi les exemples, selon le scénario choisi."""
    hasard = np.random.default_rng()
    part, types = SCENARIOS[scenario]
    choisis = ["Normal" if hasard.random() >= part else hasard.choice(types) for _ in range(debit)]
    lignes = [hasard.choice(positions_par_type()[t]) for t in choisis]
    return exemples().iloc[lignes].reset_index(drop=True)


def analyser_lot(sim, scenario, debit, envoi):
    """Fait classer un lot par le modèle et met à jour les totaux. Renvoie les messages du lot."""
    flux = tirer_lot(scenario, debit)
    predit, confiance, _ = detecteur.predire(modele(), flux)
    lot = pd.DataFrame({
        "heure": heure_locale().strftime("%H:%M:%S"),
        "reel": flux["Attack_type"], "predit": predit, "confiance": confiance,
    })
    lot["resultat"] = [detecteur.qualifier(r, p) for r, p in zip(lot.reel, lot.predit)]

    messages = []
    for m in lot.itertuples():
        sim["totaux"][0] += 1
        if m.reel != "Normal" and m.predit != "Normal":
            sim["totaux"][1] += 1
        elif m.resultat in COMPTEURS:
            sim["totaux"][COMPTEURS[m.resultat]] += 1
        sim["par_type"][m.predit] = sim["par_type"].get(m.predit, 0) + 1
        messages.append({"h": m.heure, "r": m.reel, "p": m.predit,
                         "c": round(100 * m.confiance), "q": m.resultat})
    sim["derniers"] = (messages[::-1] + sim["derniers"])[:20]
    sim["tour"] += 1

    if envoi:
        try:
            sim["envoyes"] += envoi_elastic.envoyer(client_elastic(), lot, scenario)
            sim["erreur"] = ""
        except Exception as e:
            sim["erreur"] = f"Envoi vers Elasticsearch impossible : {e}"
    return messages


def agir():
    """Bouton pressé dans la scène : démarrer, mettre en pause ou remettre à zéro."""
    action = etat.controle.action
    if action == "basculer":
        etat.simulation["en_cours"] = not etat.simulation["en_cours"]
    elif action == "zero":
        remettre_a_zero()
    etat.relancer = action is not None


def page_direct():
    sim, relie = etat.simulation, elastic_connecte()
    st.header("En direct : le contrôleur face à de vrais messages", anchor=False)
    with st.container(horizontal=True, horizontal_alignment="distribute", key="choix"):
        scenario = st.segmented_control("Trafic", list(SCENARIOS), default="Trafic mixte", required=True,
                                        key="scenario", persist_state="session")
        vitesse = st.segmented_control("Vitesse", list(VITESSES), default="Normale", required=True,
                                       key="vitesse", persist_state="session")
    envoi = relie and st.toggle(
        "Envoyer les résultats à Elasticsearch", value=True, key="envoi", persist_state="session",
        help=f"Index {envoi_elastic.INDEX}, visible en direct dans Kibana.")

    @st.fragment(run_every=1.0 if sim["en_cours"] else None)
    def scene():
        if etat.pop("relancer", False):
            st.rerun()   # la page entière repart, avec ou sans minuterie
        lot = analyser_lot(sim, scenario, VITESSES[vitesse], envoi) if sim["en_cours"] else []
        interface.controle(key="controle", on_action_change=agir, data={
            "marche": sim["en_cours"], "tour": sim["tour"], "lot": lot, "totaux": sim["totaux"],
            "types": sim["par_type"], "derniers": sim["derniers"]})
        if sim["envoyes"]:
            st.caption(f"{nombre(sim['envoyes'])} documents envoyés dans l'index {envoi_elastic.INDEX}. "
                       f"[Ouvrir le tableau de bord Kibana]({envoi_elastic.TABLEAU_DE_BORD})")
        if sim["erreur"]:
            st.warning(sim["erreur"])

    scene()
    st.caption("Ce sont des messages de test. Le modèle ne les a jamais vus pendant l'entraînement. "
               "Le signe « ! » montre ses erreurs."
               + ("" if relie else " Elasticsearch n'est pas connecté : les résultats restent dans l'application."))


# ---------- À vous ----------

def protocole(m):
    if m["icmp.seq_le"] or m["icmp.checksum"]:
        return "ICMP"
    if m["udp.stream"]:
        return "UDP"
    if m["tcp.flags"] or m["tcp.checksum"] or m["tcp.ack_raw"]:
        return "TCP"
    return "ARP" if m["arp.opcode"] else "Autre"


def ligne_ticket(m):
    """Les mêmes informations que sur les tickets de la présentation."""
    texte = lambda v: "vide" if str(v) in ("0", "0.0") else str(v)
    p, web = protocole(m), str(m["http.request.method"])
    if p == "ICMP":
        numero = ("Numéro du ping", nombre(m["icmp.seq_le"]))
    elif p == "UDP":
        numero = ("Numéro du flux", nombre(m["udp.stream"]))
    else:
        numero = ("Séquence, réponse", f"{nombre(m['tcp.seq'])}, {nombre(m['tcp.ack'])}")
    return [
        ("Protocole", p), ("Drapeaux TCP", DRAPEAUX.get(int(m["tcp.flags"]), str(int(m["tcp.flags"])))),
        ("Données", f"{nombre(m['tcp.len'])} octets"),
        ("Somme de contrôle", nombre(m["icmp.checksum"] if p == "ICMP" else m["tcp.checksum"])), numero,
        ("Requête web", "vide" if web in ("0", "0.0") else web), ("Sujet MQTT", texte(m["mqtt.topic"])),
    ]


def tirer_tickets(parties=5):
    """Prépare des parties de 6 tickets : 3 messages normaux et 3 attaques, dans le désordre."""
    hasard = np.random.default_rng()
    lignes = []
    for _ in range(parties):
        types = ["Normal"] * 3 + list(hasard.choice(ATTAQUES, 3, replace=False))
        hasard.shuffle(types)
        lignes += [int(hasard.choice(positions_par_type()[t])) for t in types]
    m = exemples().iloc[lignes].reset_index(drop=True)
    predit, confiance, _ = detecteur.predire(modele(), m)
    return [{"champs": ligne_ticket(l), "reel": l["Attack_type"], "modele": p, "conf": round(100 * c),
             "pourquoi": detecteur.DESCRIPTIONS[l["Attack_type"]]}
            for (_, l), p, c in zip(m.iterrows(), predit, confiance)]


def page_jeu():
    st.header("À vous de contrôler : laisser passer ou arrêter ?", anchor=False)
    if "tickets" not in etat:
        etat.tickets = tirer_tickets()
    interface.jeu(key="jeu", data={"tickets": etat.tickets})


# ---------- Tester ----------

def accorder_tcp(flux):
    """Les indicateurs TCP se déduisent des drapeaux : on les garde cohérents."""
    d = int(flux["tcp.flags"])
    flux["tcp.flags.ack"] = float(bool(d & 16))
    flux["tcp.connection.syn"] = float(d & 18 == 2)
    flux["tcp.connection.synack"] = float(d & 18 == 18)
    flux["tcp.connection.rst"] = float(bool(d & 4))
    flux["tcp.connection.fin"] = float(bool(d & 1))


def autre_ticket():
    etat.tirage += 1


def en_votes(probas):
    """Transforme les probabilités en 100 voix entières, en gardant au plus cinq types."""
    p = 100 * probas.sort_values(ascending=False)
    voix = np.floor(p).astype(int)
    for t in (p - voix).sort_values(ascending=False).index[: 100 - int(voix.sum())]:
        voix[t] += 1
    voix = voix[voix > 0]
    votes = [(t, int(v)) for t, v in voix.head(5).items()]
    reste = 100 - sum(v for _, v in votes)
    return votes + ([("Autres types", reste)] if reste else [])


def tester_message():
    gauche, droite = st.container(key="essai").columns([1.12, 1], gap="large")
    with gauche, st.container(key="ticket"):
        a, b = st.columns([1.5, 1], vertical_alignment="bottom")
        choix = a.selectbox("Type de message", TYPES, index=TYPES.index("DDoS_TCP"),
                            key="type", persist_state="session")
        b.button("Autre ticket", on_click=autre_ticket, width="stretch")
        lignes = positions_par_type()[choix]
        ligne = int(lignes[etat.tirage % len(lignes)])
        origine = exemples().iloc[ligne]
        flux = origine.copy()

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
                entier = int(origine[champ])   # quelques numéros du dataset ne sont pas entiers
                valeur = zone.number_input(nom, min_value=0, value=entier, step=1, key=cle)
                if valeur != entier:
                    flux[champ] = float(valeur)
        accorder_tcp(flux)
        modifies = [c for c in CHAMPS_MODIFIABLES if str(flux[c]) != str(origine[c])]

    predit, confiance, probas = detecteur.predire(modele(), flux.to_frame().T)
    predit = predit.iloc[0]
    if modifies:
        s = "s" if len(modifies) > 1 else ""
        phrase = f"Ticket modifié à partir d'un exemple {choix} : {len(modifies)} valeur{s} changée{s}."
    else:
        phrase = f"Vrai type : {choix}. " + {
            "Correct": "Le modèle a raison.",
            "Mauvais type": "Le modèle arrête l'attaque, mais il se trompe de type.",
            "Attaque manquée": "Le modèle a manqué cette attaque.",
            "Fausse alerte": "C'est une fausse alerte."}[detecteur.qualifier(choix, predit)]
    with droite:
        interface.verdict(key="verdict", data={
            "predit": predit, "description": detecteur.DESCRIPTIONS[predit], "phrase": phrase,
            "votes": en_votes(probas.iloc[0])})
        with st.expander("Voir les 46 informations du ticket"):
            st.dataframe(pd.DataFrame({"Information": detecteur.COLONNES,
                                       "Valeur": [str(flux[c]) for c in detecteur.COLONNES]}),
                         hide_index=True, height=280)


@st.cache_data
def fichier_exemple():
    return exemples().sample(300, random_state=7).to_csv(index=False).encode("utf-8")


@st.cache_data(show_spinner="Le contrôleur lit le fichier...", max_entries=3)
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


def tester_fichier():
    a, b = st.columns([2.2, 1], vertical_alignment="center", gap="large")
    fichier = a.file_uploader("Fichier CSV au format Edge-IIoTset", type="csv")
    b.download_button("Télécharger un exemple", fichier_exemple(), "messages_exemple.csv", "text/csv",
                      width="stretch")
    b.caption("300 messages de test, à déposer dans la zone de gauche.")
    if fichier is None:
        return
    try:
        r = analyser_fichier(fichier)
    except Exception as e:
        noms = str(e).split(", ")
        if noms[0].startswith("Colonnes absentes"):
            reste = f" et {len(noms) - 6} autres" if len(noms) > 6 else ""
            st.error(f"Ce fichier ne peut pas être analysé. {', '.join(noms[:6])}{reste}.")
        else:
            st.error("Ce fichier n'est pas un CSV lisible. Essayez avec le fichier d'exemple.")
        return

    compteurs = [(nombre(len(r)), "messages"), (nombre((r.type_predit != "Normal").sum()), "messages arrêtés")]
    if "resultat" in r:
        compteurs += [(nombre((r.resultat == "Attaque manquée").sum()), "attaques manquées"),
                      (nombre((r.resultat == "Fausse alerte").sum()), "fausses alertes")]
    gauche, droite = st.columns([1, 1.25], gap="large")
    with gauche:
        interface.bilan(key="bilan", data={
            "compteurs": compteurs, "types": [(t, int(n)) for t, n in r.type_predit.value_counts().items()]})
    with droite:
        st.dataframe(r.head(1000).assign(confiance=lambda d: 100 * d.confiance),
                     hide_index=True, height=430, column_config={
            "ligne": "Ligne", "type_predit": "Réponse du modèle", "type_reel": "Vrai type",
            "resultat": "Résultat", "confiance": st.column_config.ProgressColumn("Confiance", **BARRE)})
        st.download_button("Télécharger les réponses", r.to_csv(index=False).encode("utf-8"),
                           "resultats_detection.csv", "text/csv")
    if "resultat" in r:
        st.caption(f"Type exact trouvé : {pourcent((r.resultat == 'Correct').sum(), len(r))}. Ce score est trop "
                   "optimiste si le fichier contient des messages de l'entraînement. C'est le cas du dataset complet.")


def page_tester():
    st.header("Tester un message ou un fichier", anchor=False)
    mode = st.segmented_control("Que tester ?", ["Un message", "Un fichier CSV"], default="Un message",
                                required=True, key="mode", persist_state="session", label_visibility="collapsed")
    if mode == "Un message":
        tester_message()
    else:
        tester_fichier()


# ---------- Résultats ----------

def matrice(m, ordre):
    """Matrice de confusion, en part de chaque ligne."""
    lignes = []
    for i, reel in enumerate(m["classes"]):
        for j, predit in enumerate(m["classes"]):
            part = m["confusion"][i][j] / m["nombre"][i]
            lignes.append((reel, predit, m["confusion"][i][j], part, pourcent(part),
                           pourcent(part, decimales=0) if part >= 0.02 else ""))
    d = pd.DataFrame(lignes, columns=["reel", "predit", "n", "part", "texte", "court"])
    axe = {"ticks": False, "domain": False, "labelOverlap": False, "labelColor": ENCRE, "titleColor": ENCRE}
    base = alt.Chart(d).encode(
        x=alt.X("predit:N", sort=ordre, title="Réponse du modèle",
                axis=alt.Axis(labelAngle=-40, orient="top", labelLimit=160, **axe)),
        y=alt.Y("reel:N", sort=ordre, title="Vrai type", axis=alt.Axis(labelFlush=False, labelLimit=170, **axe)))
    cases = base.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.condition("datum.reel == datum.predit",
                            alt.Color("part:Q", legend=None, scale=alt.Scale(domain=[0, 1], range=["#EEF0F4", BLEU])),
                            alt.value("#EEF0F4")),
        tooltip=[alt.Tooltip("reel:N", title="Vrai type"), alt.Tooltip("predit:N", title="Réponse du modèle"),
                 alt.Tooltip("n:Q", title="Messages", format=","), alt.Tooltip("texte:N", title="Part de la ligne")])
    fautes = base.transform_filter("datum.reel != datum.predit").mark_rect(
        stroke="white", strokeWidth=2, color=ROUGE).encode(
        opacity=alt.Opacity("part:Q", legend=None, scale=alt.Scale(domain=[0, 0.25], range=[0, 0.85], clamp=True)))
    textes = base.mark_text(fontSize=11, font="Overpass").encode(
        text="court:N", color=alt.condition("datum.reel == datum.predit", alt.value("white"), alt.value(ENCRE)))
    return (cases + fautes + textes).properties(height=620).configure_view(strokeWidth=0)


def page_resultats():
    m = metriques()
    ordre = list(pd.Series(m["rappel"], m["classes"]).sort_values(ascending=False).index)   # du mieux reconnu au moins bien
    arretees = pourcent(m["attaques"] - m["attaques_manquees"], m["attaques"])
    st.header(f"Résultats sur {nombre(m['flux_test'])} messages jamais vus par le modèle", anchor=False)
    interface.resultats(key="resultats", data={
        "classes": m["classes"], "confusion": m["confusion"], "ordre": ordre,
        "chiffres": [(arretees, "des attaques sont arrêtées"),
                     (pourcent(m["accuracy"]), "des messages ont le type exact, parmi 15"),
                     (pourcent(m["fausses_alertes"], m["normaux"]), "des messages normaux sont arrêtés par erreur")]})
    st.caption(f"En nombres : {nombre(m['attaques_manquees'])} attaques manquées sur {nombre(m['attaques'])}, et "
               f"{nombre(m['fausses_alertes'])} fausses alertes sur {nombre(m['normaux'])} messages normaux.")

    with st.expander("Voir la matrice de confusion"):
        st.caption("Chaque ligne est un vrai type. Ses pourcentages font 100\u00a0%. "
                   "Les bonnes réponses sont en bleu, les erreurs en rouge.")
        st.altair_chart(matrice(m, ordre), key="confusion")
    with st.expander("Voir le détail par type"):
        detail = pd.DataFrame({"type": m["classes"], "nombre": m["nombre"], "rappel": [100 * v for v in m["rappel"]],
                               "precision": [100 * v for v in m["precision"]]}).set_index("type").loc[ordre].reset_index()
        st.dataframe(detail, hide_index=True, height="content", column_config={
            "type": "Vrai type", "nombre": st.column_config.NumberColumn("Messages de test", format="localized"),
            "rappel": st.column_config.ProgressColumn(
                "Rappel", help="Part des messages de ce type bien reconnus.", **BARRE),
            "precision": st.column_config.ProgressColumn(
                "Précision", help="Quand le modèle annonce ce type, part des fois où il a raison.", **BARRE)})
    with st.expander("Pourquoi ce score est plus bas que celui du notebook W2 (92,87\u00a0%)"):
        st.markdown(
            "Dans le fichier d'origine, le même zéro est écrit de deux façons, `0` ou `0.0`, "
            "et cette écriture dépend du type de trafic. Le modèle du notebook s'en servait pour deviner "
            "la réponse. Il regardait l'encre du ticket, pas le voyageur.\n\n"
            "Le modèle de cette application est entraîné avec une seule écriture du zéro. Son score est "
            "plus bas, mais il mesure une vraie détection. Le script `app/verifier_zeros.py` refait "
            "la comparaison.")


# ---------- Le menu et la page choisie ----------

etat.setdefault("page", 0)
etat.setdefault("tirage", 0)
if "tour" not in etat.get("simulation", {}):   # première visite, ou page ouverte avant une mise à jour du site
    remettre_a_zero()


def changer_de_page():
    if etat.ligne.aller is not None:
        etat.page = int(etat.ligne.aller)
        etat.simulation["en_cours"] = False
        etat.pop("tickets", None)   # de nouveaux tickets à chaque visite


def commencer():
    etat.page = 1
    etat.simulation["en_cours"] = True


interface.ligne(key="ligne", data={"noms": PAGES, "page": etat.page}, on_aller_change=changer_de_page)
if etat.page == 0:
    interface.depart(key="depart", on_commencer_change=commencer)
else:
    with st.container(key="corps"):
        [None, page_direct, page_jeu, page_tester, page_resultats][etat.page]()
