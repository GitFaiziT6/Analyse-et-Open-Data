# scripts/visualisation.py

import os
import networkx as nx
import folium
import matplotlib.pyplot as plt
import matplotlib.colors
import numpy as np


# ============================================================
# 1. VISUALISATION DE LA CENTRALITÉ
# ============================================================

def creer_carte_centralite_intermediaire(
    G: nx.Graph,
    chemin_sortie: str = "visualisation/carte_centralite.html"
):
    """
    Carte interactive de centralité d'intermédiarité.
    """

    print("-> Création de la carte interactive de Centralité...")

    centralites = nx.get_node_attributes(
        G,
        "betweenness_centrality"
    )

    if not centralites or not any(centralites.values()):

        print(
            "Erreur : centralité absente ou nulle."
        )

        max_centralite = 1

    else:
        max_centralite = max(centralites.values())

    # ========================================================
    # Centre de carte
    # ========================================================

    lats = [
        d["latitude"]
        for _, d in G.nodes(data=True)
        if "latitude" in d
    ]

    lons = [
        d["longitude"]
        for _, d in G.nodes(data=True)
        if "longitude" in d
    ]

    if not lats or not lons:
        print("Erreur : coordonnées manquantes.")
        return

    center_lat = np.mean(lats)
    center_lon = np.mean(lons)

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12
    )

    # ========================================================
    # Arêtes
    # ========================================================

    for u, v, data in G.edges(data=True):

        if u not in G.nodes or v not in G.nodes:
            continue

        data_u = G.nodes[u]
        data_v = G.nodes[v]

        if (
            "latitude" not in data_u or
            "longitude" not in data_u or
            "latitude" not in data_v or
            "longitude" not in data_v
        ):
            continue

        coords_u = (
            data_u["latitude"],
            data_u["longitude"]
        )

        coords_v = (
            data_v["latitude"],
            data_v["longitude"]
        )

        folium.PolyLine(
            [coords_u, coords_v],
            color="gray",
            weight=0.5,
            opacity=0.4
        ).add_to(m)

    # ========================================================
    # Stations
    # ========================================================

    for code, data in G.nodes(data=True):

        if "latitude" not in data or "longitude" not in data:
            continue

        lat = data["latitude"]
        lon = data["longitude"]

        centrality_score = data.get(
            "betweenness_centrality",
            0
        )

        bikes = data.get(
            "bikes_available",
            0
        )

        capacity = data.get(
            "capacity",
            1
        )

        radius = 5 + 20 * (
            centrality_score / max_centralite
        )

        color = (
            "darkred"
            if bikes == 0 else
            "darkgreen"
            if bikes >= capacity * 0.8 else
            "blue"
        )

        popup_text = (
            f"<b>{data.get('name', code)}</b><br>"
            f"Vélos : {bikes}/{capacity}<br>"
            f"Centralité : {centrality_score:.4f}"
        )

        folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            tooltip=data.get("name", code),
            popup=popup_text
        ).add_to(m)

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    m.save(chemin_sortie)

    print(f"-> Carte sauvegardée : {chemin_sortie}")


# ============================================================
# 2. COMMUNAUTÉS LOUVAIN
# ============================================================

def creer_carte_communautes(
    G: nx.Graph,
    chemin_sortie: str = "visualisation/carte_communautes.html"
):
    """
    Carte des communautés Louvain.
    """

    print("-> Création de la carte des Communautés...")

    partitions = nx.get_node_attributes(
        G,
        "community"
    )

    if not partitions:
        print("Erreur : aucune communauté.")
        return

    community_ids = sorted(
        set(partitions.values())
    )

    cmap = plt.cm.get_cmap(
        "viridis",
        len(community_ids)
    )

    color_map = {
        cid: matplotlib.colors.rgb2hex(cmap(i)[:3])
        for i, cid in enumerate(community_ids)
    }

    center_lat = np.mean([
        d["latitude"]
        for _, d in G.nodes(data=True)
    ])

    center_lon = np.mean([
        d["longitude"]
        for _, d in G.nodes(data=True)
    ])

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12
    )

    for code, data in G.nodes(data=True):

        color = color_map.get(
            data.get("community"),
            "gray"
        )

        popup_text = (
            f"<b>{data['name']}</b><br>"
            f"Communauté : {data.get('community')}<br>"
            f"Vélos : {data['bikes_available']}"
        )

        folium.CircleMarker(
            location=[
                data["latitude"],
                data["longitude"]
            ],
            radius=7,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            tooltip=data["name"],
            popup=popup_text
        ).add_to(m)

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    m.save(chemin_sortie)

    print(f"-> Carte sauvegardée : {chemin_sortie}")


# ============================================================
# 3. GRAPHE ABSTRAIT PNG
# ============================================================

def creer_graphe_abstrait_png(
    G: nx.Graph,
    chemin_sortie: str = "visualisation/graphe_abstrait.png"
):
    """
    Génère un PNG du graphe.
    """

    print("-> Création du graphe abstrait PNG...")

    if not G.nodes():
        print("Erreur : graphe vide.")
        return

    pos = {
        node: (
            data["longitude"],
            data["latitude"]
        )
        for node, data in G.nodes(data=True)
    }

    betweenness = nx.get_node_attributes(
        G,
        "betweenness_centrality"
    )

    if not betweenness:
        node_sizes = 50

    else:

        max_btw = (
            max(betweenness.values())
            if max(betweenness.values()) > 0
            else 1
        )

        node_sizes = [
            200 * (
                betweenness.get(node, 0) / max_btw
            ) + 50
            for node in G.nodes()
        ]

    bikes = nx.get_node_attributes(
        G,
        "bikes_available"
    )

    capacity = nx.get_node_attributes(
        G,
        "capacity"
    )

    node_colors = []

    for node in G.nodes():

        node_capacity = capacity.get(node, 1)
        node_bikes = bikes.get(node, 0)

        if node_capacity == 0:
            node_colors.append("purple")
            continue

        ratio = node_bikes / node_capacity

        if ratio <= 0.1:
            node_colors.append("red")

        elif ratio >= 0.8:
            node_colors.append("green")

        else:
            node_colors.append("blue")

    plt.figure(figsize=(10, 10))

    nx.draw_networkx_edges(
        G,
        pos,
        edge_color="gray",
        alpha=0.4
    )

    nx.draw_networkx_nodes(
        G,
        pos,
        node_size=node_sizes,
        node_color=node_colors,
        alpha=0.8
    )

    plt.title(
        "Graphe Vélib — Connexions & État"
    )

    plt.axis("off")

    plt.tight_layout()

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    plt.savefig(chemin_sortie)

    plt.close()

    print(f"-> PNG sauvegardé : {chemin_sortie}")


# ============================================================
# 4. CARTE DE DÉSÉQUILIBRE
# ============================================================

def creer_carte_desequilibre(
    G: nx.Graph,
    chemin_sortie: str = "visualisation/carte_desequilibre.html"
):
    """
    Carte des stations en surplus/déficit.
    """

    print("-> Création de la carte de Déséquilibre...")

    balances = nx.get_node_attributes(
        G,
        "flow_balance"
    )

    if not balances:
        print("Erreur : flow_balance absent.")
        return

    max_magnitude = max(
        abs(b)
        for b in balances.values()
    ) if balances else 1

    lats = [
        d["latitude"]
        for _, d in G.nodes(data=True)
        if "latitude" in d
    ]

    lons = [
        d["longitude"]
        for _, d in G.nodes(data=True)
        if "longitude" in d
    ]

    m = folium.Map(
        location=[np.mean(lats), np.mean(lons)],
        zoom_start=12
    )

    for code, data in G.nodes(data=True):

        status = data.get(
            "rebalancing_status",
            "UNKNOWN"
        )

        balance = data.get(
            "flow_balance",
            0
        )

        if status == 'SURPLUS':
            color = "darkgreen"

        elif status == 'DEFICIT':
            color = "darkred"

        else:
            color = "gray"

        radius = (
            5 + 20 * (
                abs(balance) / max_magnitude
            )
            if max_magnitude > 0
            else 5
        )

        popup_text = (
            f"<b>{data.get('name', code)}</b><br>"
            f"Statut : {status}<br>"
            f"Balance : {balance} vélos"
        )

        folium.CircleMarker(
            location=[
                data["latitude"],
                data["longitude"]
            ],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            tooltip=data.get("name", code),
            popup=popup_text
        ).add_to(m)

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    m.save(chemin_sortie)

    print(f"-> Carte sauvegardée : {chemin_sortie}")


# ============================================================
# 5. CARTE DES TRANSFERTS OPTIMAUX
# ============================================================

def creer_carte_transferts_optimaux(
    G: nx.Graph,
    transferts: list,
    distance_totale: float,
    chemin_sortie: str = "visualisation/carte_transferts.html"
):
    """
    Carte des transferts optimaux via réseau routier.
    """

    print("-> Création de la carte des transferts optimaux...")

    lats = [
        d["latitude"]
        for _, d in G.nodes(data=True)
        if "latitude" in d
    ]

    lons = [
        d["longitude"]
        for _, d in G.nodes(data=True)
        if "longitude" in d
    ]

    if not lats or not lons:
        print("Erreur : coordonnées manquantes.")
        return

    m = folium.Map(
        location=[np.mean(lats), np.mean(lons)],
        zoom_start=13
    )

    # ========================================================
    # Marqueurs stations
    # ========================================================

    for code, data in G.nodes(data=True):

        status = data.get(
            "rebalancing_status",
            "NEUTRAL"
        )

        if status not in ['SURPLUS', 'DEFICIT']:
            continue

        color = (
            "green"
            if status == 'SURPLUS'
            else "red"
        )

        icon = (
            "plus"
            if status == 'SURPLUS'
            else "minus"
        )

        folium.Marker(
            location=[
                data["latitude"],
                data["longitude"]
            ],
            icon=folium.Icon(
                color=color,
                icon=icon,
                prefix='fa'
            ),
            tooltip=f"{data.get('name', code)} ({status})",
            popup=(
                f"Balance : "
                f"{data.get('flow_balance', 0)} vélos"
            )
        ).add_to(m)

    # ========================================================
    # Tracés des transferts
    # ========================================================

    if transferts:

        max_q = max(
            t['quantity']
            for t in transferts
        )

        for t in transferts:

            coords = t.get('itinerary', [])

            # Fallback ligne droite
            if len(coords) < 2:

                s_node = G.nodes[t['source']]
                d_node = G.nodes[t['destination']]

                coords = [
                    [
                        s_node['latitude'],
                        s_node['longitude']
                    ],
                    [
                        d_node['latitude'],
                        d_node['longitude']
                    ]
                ]

            weight = 3 + 7 * (
                t['quantity'] / max_q
            )

            # ====================================================
            # Trajet
            # ====================================================

            folium.PolyLine(
                locations=coords,
                weight=weight,
                color='#27ae60',
                opacity=0.8,
                tooltip=(
                    f"Déplacer "
                    f"{t['quantity']} vélos"
                ),
                popup=(
                    f"Source : {t['source']}<br>"
                    f"Destination : {t['destination']}<br>"
                    f"Distance : {t['distance_km']:.2f} km"
                )
            ).add_to(m)

            # ====================================================
            # Marqueur départ
            # ====================================================

            folium.Marker(
                location=coords[0],
                icon=folium.Icon(
                    color='blue',
                    icon='arrow-up',
                    prefix='fa'
                ),
                popup=(
                    f"Source : {t['source']}<br>"
                    f"Prendre {t['quantity']} vélos"
                )
            ).add_to(m)

            # ====================================================
            # Marqueur arrivée
            # ====================================================

            folium.Marker(
                location=coords[-1],
                icon=folium.Icon(
                    color='red',
                    icon='arrow-down',
                    prefix='fa'
                ),
                popup=(
                    f"Destination : {t['destination']}<br>"
                    f"Déposer {t['quantity']} vélos"
                )
            ).add_to(m)

    # ========================================================
    # Légende
    # ========================================================

    html_legend = f"""
    <div style="
        position: fixed;
        bottom: 50px;
        left: 50px;
        width: 280px;
        height: 110px;
        border:2px solid grey;
        z-index:9999;
        font-size:12px;
        background-color:white;
        padding:10px;
        border-radius:5px;
        opacity:0.95;
    ">
      <b>Rééquilibrage Vélib</b><br><br>

      🟢 Ligne verte = trajet camion<br>
      🔵 Marqueur bleu = station source<br>
      🔴 Marqueur rouge = station destination<br><br>

      Distance totale :
      <b>{distance_totale:.2f} km</b><br>

      Nombre de trajets :
      <b>{len(transferts)}</b>
    </div>
    """

    m.get_root().html.add_child(
        folium.Element(html_legend)
    )

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    m.save(chemin_sortie)

    print(f"-> Carte sauvegardée : {chemin_sortie}")


# ============================================================
# 6. CARTE FOCUS TRAJETS
# ============================================================

def creer_carte_focus_trajets(
    G: nx.Graph,
    transferts: list,
    chemin_sortie: str = "visualisation/carte_focus_trajets.html"
):
    """
    Carte focalisée uniquement sur les trajets
    de rééquilibrage.
    """

    print("-> Création de la carte focus trajets...")

    m = folium.Map(
        location=[48.8566, 2.3522],
        zoom_start=12
    )

    for t in transferts:

        coords = t.get('itinerary', [])

        # ====================================================
        # Fallback ligne droite
        # ====================================================

        if len(coords) < 2:

            s_node = G.nodes[t['source']]
            d_node = G.nodes[t['destination']]

            coords = [
                [
                    s_node['latitude'],
                    s_node['longitude']
                ],
                [
                    d_node['latitude'],
                    d_node['longitude']
                ]
            ]

        # ====================================================
        # Ligne trajet
        # ====================================================

        folium.PolyLine(
            locations=coords,
            weight=5,
            color='#27ae60',
            opacity=0.8,
            tooltip=(
                f"Déplacer "
                f"{t['quantity']} vélos"
            )
        ).add_to(m)

        # ====================================================
        # Source
        # ====================================================

        folium.Marker(
            location=coords[0],
            icon=folium.Icon(
                color='blue',
                icon='arrow-up',
                prefix='fa'
            ),
            popup=(
                f"Source : {t['source']}<br>"
                f"Prendre {t['quantity']} vélos"
            )
        ).add_to(m)

        # ====================================================
        # Destination
        # ====================================================

        folium.Marker(
            location=coords[-1],
            icon=folium.Icon(
                color='red',
                icon='arrow-down',
                prefix='fa'
            ),
            popup=(
                f"Destination : {t['destination']}<br>"
                f"Déposer {t['quantity']} vélos"
            )
        ).add_to(m)

    os.makedirs(
        os.path.dirname(chemin_sortie),
        exist_ok=True
    )

    m.save(chemin_sortie)

    print(f"-> Carte focus sauvegardée : {chemin_sortie}")