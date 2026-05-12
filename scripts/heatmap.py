# scripts/heatmap.py

import os
import numpy as np
import folium
from folium.plugins import HeatMap

def creer_heatmap_densite(df_stations, chemin_sortie="visualisation/heatmap_densite.html"):
    """
    Crée une Heatmap de densité des stations Vélib'.
    
    Deux modes possibles :
    - densité des stations
    - densité pondérée par le nombre de vélos disponibles
    """
    print("-> Création de la Heatmap de densité...")

    if df_stations is None or df_stations.empty:
        print("Erreur : aucune donnée de station disponible.")
        return

    # Centre de la carte
    center_lat = np.mean(df_stations["latitude"])
    center_lon = np.mean(df_stations["longitude"])

    m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles="cartodb positron")

    # --- 1. Densité simple (chaque station = 1 point) ---
    points = df_stations[["latitude", "longitude"]].values.tolist()
    HeatMap(points, radius=10, blur=15, name="Densité des stations").add_to(m)

    # --- 2. Densité pondérée (par vélos disponibles) ---
    if "numbikesavailable" in df_stations.columns:
        poids = df_stations[["latitude", "longitude", "numbikesavailable"]].values.tolist()
        HeatMap(
            poids,
            radius=15,
            blur=25,
            name="Densité (pondérée par vélos disponibles)",
            gradient={0.4: 'blue', 0.65: 'lime', 1: 'red'}
        ).add_to(m)

    folium.LayerControl().add_to(m)

    os.makedirs(os.path.dirname(chemin_sortie), exist_ok=True)
    m.save(chemin_sortie)

    print(f"-> Heatmap sauvegardée : {chemin_sortie}")
    return chemin_sortie
