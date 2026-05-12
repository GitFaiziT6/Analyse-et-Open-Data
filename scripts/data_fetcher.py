import requests
import pandas as pd
from datetime import datetime
import os

# --- Chemins de fichiers ---
CHEMIN_HISTORIQUE = "data/raw/velib_dispo_historique.csv"
PATH_LAST_STATE = "data/processed/last_velib_state.csv"
API_URL = (
    "https://opendata.paris.fr/api/explore/v2.1/catalog/"
    "datasets/velib-disponibilite-en-temps-reel/records?limit=100"
)

def telecharger_et_archiver_donnees():
    """Télécharge, nettoie et archive les données Vélib."""
    print("-> Téléchargement des données en temps réel...")

    try:
        response = requests.get(API_URL)
        response.raise_for_status()
        data = response.json()

        records = data.get("results", [])
        if not records:
            print("Aucun enregistrement trouvé.")
            return None

        df_actuel = pd.DataFrame(records)
        
        # --- SÉCURITÉ : Nettoyage des données ---
        # On supprime les lignes où 'coordonnees_geo' est None pour éviter le TypeError
        if "coordonnees_geo" in df_actuel.columns:
            df_actuel = df_actuel.dropna(subset=["coordonnees_geo"])
        else:
            print("Erreur : Colonne 'coordonnees_geo' absente des données API.")
            return None

        df_actuel["timestamp"] = datetime.now()

        # Extraction sécurisée des coordonnées
        df_actuel["latitude"] = df_actuel["coordonnees_geo"].apply(lambda x: x["lat"] if isinstance(x, dict) else None)
        df_actuel["longitude"] = df_actuel["coordonnees_geo"].apply(lambda x: x["lon"] if isinstance(x, dict) else None)
        
        # On supprime les éventuels nouveaux None après extraction (au cas où)
        df_actuel = df_actuel.dropna(subset=["latitude", "longitude"])

        os.makedirs(os.path.dirname(PATH_LAST_STATE), exist_ok=True)
        os.makedirs(os.path.dirname(CHEMIN_HISTORIQUE), exist_ok=True)

        cols = [
            "stationcode", "name", "capacity", "numbikesavailable",
            "numdocksavailable", "latitude", "longitude", "timestamp"
        ]

        # Sauvegarde de l'état actuel
        df_actuel[cols].to_csv(PATH_LAST_STATE, index=False)

        # Archivage historique
        if os.path.exists(CHEMIN_HISTORIQUE):
            df_actuel[cols].to_csv(CHEMIN_HISTORIQUE, mode="a", header=False, index=False)
        else:
            df_actuel[cols].to_csv(CHEMIN_HISTORIQUE, index=False)

        print(f"-> {len(df_actuel)} stations téléchargées et archivées.")
        return df_actuel

    except Exception as e:
        print(f"Erreur lors de la récupération des données : {e}")
        return None

def calculer_flux_moyen_historique():
    """Calcule la variation de vélos entre T et T-1."""
    if not os.path.exists(PATH_LAST_STATE):
        print("Fichier précédent introuvable.")
        return pd.DataFrame()

    print("-> Calcul du flux moyen...")
    df_prev = pd.read_csv(PATH_LAST_STATE)
    df_new = telecharger_et_archiver_donnees()

    if df_new is None or df_new.empty:
        return pd.DataFrame()

    df_merged = df_new.merge(df_prev, on="stationcode", suffixes=("_new", "_prev"))
    df_merged["delta_bikes"] = df_merged["numbikesavailable_new"] - df_merged["numbikesavailable_prev"]
    
    return df_merged[["stationcode", "delta_bikes"]]