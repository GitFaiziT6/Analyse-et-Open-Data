# scripts/graph_builder.py (CORRIGÉ)

import pandas as pd
import networkx as nx

from sklearn.metrics.pairwise import haversine_distances
import numpy as np


def construire_graphe_par_proximite(df_stations: pd.DataFrame, rayon_max_km: float = 0.5):
    # ... (le début de la fonction reste inchangé)
    
    # Sécurité : validation du DataFrame
    required_columns = {
        "stationcode", "name", "latitude", "longitude",
        "capacity", "numbikesavailable", "numdocksavailable"
    }

    if not required_columns.issubset(df_stations.columns):
        raise ValueError(f"Colonnes manquantes dans df_stations. Requises : {required_columns}")

    G = nx.Graph()

    # ---------------------------------------------------------------------
    # 1. AJOUT DES NOEUDS
    # ---------------------------------------------------------------------
    for _, row in df_stations.iterrows():
        G.add_node(
            row["stationcode"],
            name=row["name"],
            latitude=row["latitude"],
            longitude=row["longitude"],
            capacity=row["capacity"],
            bikes_available=row["numbikesavailable"],
            docks_available=row["numdocksavailable"]
        )

    # ---------------------------------------------------------------------
    # 2. CALCUL DES ARÊTES PAR PROXIMITÉ
    # ---------------------------------------------------------------------

    # a. Coordonnées pour Haversine → conversion en radians
    coords = df_stations[["latitude", "longitude"]].values
    coords_rad = np.radians(coords)

    # b. Station codes
    station_codes = df_stations["stationcode"].tolist()

    # c. Matrice des distances Haversine (en km)
    R_TERRE = 6371
    dist_matrix_km = haversine_distances(coords_rad, coords_rad) * R_TERRE

    n = len(station_codes)

    # d. Création des arêtes
    for i in range(n):
        for j in range(i + 1, n):
            distance = dist_matrix_km[i, j]

            if distance <= rayon_max_km:
                G.add_edge(
                    station_codes[i],
                    station_codes[j],
                    weight=distance
                )

    print(f"-> Graphe construit : {G.number_of_nodes()} nœuds et {G.number_of_edges()} arêtes.")

    # Correction de la KeyError
    G.graph['rayon'] = rayon_max_km 
    
    return G