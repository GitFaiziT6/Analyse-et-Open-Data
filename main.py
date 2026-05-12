import os
import networkx as nx
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from datetime import datetime

import community.community_louvain as community_louvain

# ============================================================
# IMPORTS LOCAUX
# ============================================================

from scripts.data_fetcher import telecharger_et_archiver_donnees
from scripts.graph_builder import construire_graphe_par_proximite
from scripts.heatmap import creer_heatmap_densite
from scripts.dashboard import generer_dashboard
from scripts.rebalancing import (
    calculer_desequilibre,
    optimiser_trajets_reequilibrage
)

from scripts.visualisation import (
    creer_carte_centralite_intermediaire,
    creer_carte_communautes,
    creer_graphe_abstrait_png,
    creer_carte_desequilibre,
    creer_carte_transferts_optimaux,
    creer_carte_focus_trajets
)

# ============================================================
# DB IMPORT
# ============================================================

import database  # ton nouveau module SQLite

# ============================================================
# CONFIGURATION
# ============================================================

RAYONS_A_TESTER = [1.5]

CHEMIN_VISU_DIR = os.path.join("static", "cartes")

# ============================================================
# STRUCTURE DOSSIERS
# ============================================================

def preparer_structure():

    for dossier in ["data/raw", "data/processed", CHEMIN_VISU_DIR]:
        os.makedirs(dossier, exist_ok=True)

    print(f"-> Structure OK : {CHEMIN_VISU_DIR}")

# ============================================================
# SAUVEGARDE HYBRIDE (FICHIER + DB)
# ============================================================

def sauvegarde_hybride(type_carte, html_path):

    try:
        with open(html_path, "r", encoding="utf-8") as f:
            html_contenu = f.read()

        # 1. DB
        database.sauvegarder_en_db(type_carte, html_contenu)

    except Exception as e:
        print(f"⚠️ Erreur sauvegarde DB {type_carte}: {e}")

# ============================================================
# PIPELINE PRINCIPAL
# ============================================================

def main():

    preparer_structure()

    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"\n--- Horodatage : {timestamp_str} ---")

    # ========================================================
    # DATA
    # ========================================================

    df_stations_actuel = telecharger_et_archiver_donnees()

    if df_stations_actuel is None or df_stations_actuel.empty:
        print("❌ Aucune donnée")
        return

    print(f"-> {len(df_stations_actuel)} stations")

    # ========================================================
    # LOOP RAYON
    # ========================================================

    for rayon in RAYONS_A_TESTER:

        print(f"\n==============================")
        print(f"RAYON {rayon} KM")
        print(f"==============================")

        # ====================================================
        # GRAPH
        # ====================================================

        G = construire_graphe_par_proximite(df_stations_actuel, rayon)

        if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
            print("⚠️ Graphe vide")
            continue

        # ====================================================
        # CENTRALITÉ
        # ====================================================

        betweenness = nx.betweenness_centrality(G, weight="weight")
        nx.set_node_attributes(G, betweenness, "betweenness_centrality")

        # ====================================================
        # COMMUNAUTÉS
        # ====================================================

        partition = community_louvain.best_partition(G, weight="weight")
        nx.set_node_attributes(G, partition, "community")

        # ====================================================
        # DÉSÉQUILIBRE
        # ====================================================

        G = calculer_desequilibre(G)

        # ====================================================
        # OPTIMISATION
        # ====================================================

        transferts_optimaux, min_distance_km = optimiser_trajets_reequilibrage(G)

        nom_base = f"R{round(rayon,1)}KM_{timestamp_str}"

        # ====================================================
        # EXPORT GEXF
        # ====================================================

        nx.write_gexf(
            G,
            os.path.join(CHEMIN_VISU_DIR, f"graphe_{nom_base}.gexf")
        )

        # ====================================================
        # VISUALISATIONS HTML
        # ====================================================

        path_cent = os.path.join(CHEMIN_VISU_DIR, f"carte_centralite_{nom_base}.html")
        creer_carte_centralite_intermediaire(G, path_cent)
        sauvegarde_hybride("centralite", path_cent)

        path_comm = os.path.join(CHEMIN_VISU_DIR, f"carte_communautes_{nom_base}.html")
        creer_carte_communautes(G, path_comm)
        sauvegarde_hybride("communautes", path_comm)

        path_des = os.path.join(CHEMIN_VISU_DIR, f"carte_desequilibre_{nom_base}.html")
        creer_carte_desequilibre(G, path_des)
        sauvegarde_hybride("desequilibre", path_des)

        path_trans = os.path.join(CHEMIN_VISU_DIR, f"carte_transferts_{nom_base}.html")
        creer_carte_transferts_optimaux(
            G,
            transferts_optimaux,
            min_distance_km,
            path_trans
        )
        sauvegarde_hybride("transferts", path_trans)

        path_focus = os.path.join(CHEMIN_VISU_DIR, f"focus_trajets_{nom_base}.html")
        creer_carte_focus_trajets(G, transferts_optimaux, path_focus)
        sauvegarde_hybride("trajets", path_focus)

        # ====================================================
        # HEATMAP
        # ====================================================

        df_nodes = pd.DataFrame([
            {
                "stationcode": node,
                "latitude": data["latitude"],
                "longitude": data["longitude"],
                "numbikesavailable": data.get("bikes_available", 0)
            }
            for node, data in G.nodes(data=True)
        ])

        path_heat = os.path.join(CHEMIN_VISU_DIR, f"heatmap_{nom_base}.html")
        creer_heatmap_densite(df_nodes, path_heat)
        sauvegarde_hybride("heatmap", path_heat)

        # ====================================================
        # GRAPHE PNG
        # ====================================================

        path_abs = os.path.join(CHEMIN_VISU_DIR, f"graphe_abstrait_{nom_base}.png")
        creer_graphe_abstrait_png(G, path_abs)

        # ====================================================
        # DASHBOARD FINAL
        # ====================================================

        path_dashboard = os.path.join(
            CHEMIN_VISU_DIR,
            f"dashboard_{nom_base}.html"
        )

        generer_dashboard(
            fichier_sortie=path_dashboard,
            carte_centralite=path_cent,
            carte_communautes=path_comm,
            graphe_abstrait_png=path_abs,
            heatmap_html=path_heat,
            desequilibre_html=path_des,
            transferts_html=path_trans,
            carte_focus_trajets=path_focus
        )

        print(f"\n✅ Dashboard : {path_dashboard}")

    print("\n==============================")
    print("✅ PIPELINE TERMINÉ")
    print("==============================")

# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()