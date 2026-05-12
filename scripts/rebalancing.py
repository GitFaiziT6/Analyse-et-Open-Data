# scripts/rebalancing.py

import math
import networkx as nx
import osmnx as ox
import numpy as np

from pulp import (
    LpProblem,
    LpVariable,
    LpMinimize,
    lpSum,
    value,
    LpStatus,
    PULP_CBC_CMD
)

# ============================================================
# PARAMÈTRES GLOBAUX
# ============================================================

SEUIL_CIBLE = 0.60
SEUIL_NEUTRALITE_RELATIVE = 0.10
RAYON_MAX_TRANSFERT = 3.0


# ============================================================
# DISTANCE HAVERSINE
# ============================================================

def get_haversine_approx_km(lat1, lon1, lat2, lon2):

    R = 6371.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)

    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


# ============================================================
# ITINÉRAIRE ROUTIER OSM
# ============================================================

def obtenir_itineraire_rue(G_vrai_route, lat_a, lon_a, lat_b, lon_b):

    orig_node = ox.nearest_nodes(G_vrai_route, X=lon_a, Y=lat_a)
    dest_node = ox.nearest_nodes(G_vrai_route, X=lon_b, Y=lat_b)

    route = ox.shortest_path(G_vrai_route, orig_node, dest_node, weight='length')

    if route is None:
        return [], 0

    coords = []

    for node in route:
        point = G_vrai_route.nodes[node]
        coords.append([point['y'], point['x']])

    route_distance = nx.path_weight(G_vrai_route, route, weight='length') / 1000.0

    return coords, route_distance


# ============================================================
# DÉSÉQUILIBRE
# ============================================================

def calculer_desequilibre(G: nx.Graph, seuil_cible: float = SEUIL_CIBLE):

    print(f"\n-> Calcul du déséquilibre (Cible : {seuil_cible*100:.0f}%)...")

    total_surplus = 0
    total_deficit = 0

    tol_low = seuil_cible * (1 - SEUIL_NEUTRALITE_RELATIVE)
    tol_high = seuil_cible * (1 + SEUIL_NEUTRALITE_RELATIVE)

    for node_id, data in G.nodes(data=True):

        capacity = data.get('capacity', 0)
        bikes = data.get('bikes_available', 0)

        if capacity <= 0:
            G.nodes[node_id]['flow_balance'] = 0
            G.nodes[node_id]['rebalancing_status'] = 'ERROR'
            continue

        cible = round(capacity * seuil_cible)
        flow = bikes - cible
        ratio = bikes / capacity

        if ratio < tol_low:
            status = 'DEFICIT'
            total_deficit += abs(flow)
        elif ratio > tol_high:
            status = 'SURPLUS'
            total_surplus += flow
        else:
            status = 'NEUTRAL'

        G.nodes[node_id]['flow_balance'] = flow
        G.nodes[node_id]['rebalancing_status'] = status

    print(f"   📦 Surplus total : {total_surplus}")
    print(f"   📉 Déficit total : {total_deficit}")

    return G


# ============================================================
# OPTIMISATION AVEC LOGIQUE "LOCAL FIRST"
# ============================================================

def optimiser_trajets_reequilibrage(G: nx.Graph, rayon_max_transfert: float = RAYON_MAX_TRANSFERT):

    print(f"\n-> Optimisation locale (Rayon max : {rayon_max_transfert} km)...")

    surplus_nodes = [n for n, d in G.nodes(data=True) if d.get('rebalancing_status') == 'SURPLUS']
    deficit_nodes = [n for n, d in G.nodes(data=True) if d.get('rebalancing_status') == 'DEFICIT']

    if not surplus_nodes or not deficit_nodes:
        print("   Aucun transfert nécessaire.")
        return [], 0

    print("   Téléchargement du réseau routier...")
    G_roads = ox.graph_from_place("Paris, France", network_type='drive')

    prob = LpProblem("Rebalancing_Local_Priority", LpMinimize)

    flow_vars = {}
    distances = {}
    itineraries = {}
    costs = []

    print("   Calcul des distances locales...")

    for s in surplus_nodes:
        for d in deficit_nodes:

            lat_s = G.nodes[s]['latitude']
            lon_s = G.nodes[s]['longitude']
            lat_d = G.nodes[d]['latitude']
            lon_d = G.nodes[d]['longitude']

            dist = get_haversine_approx_km(lat_s, lon_s, lat_d, lon_d)

            # ====================================================
            # ❌ FILTRE STRICT : pas de transfert > 3.5 km
            # ====================================================

            if dist > 3.5:
                continue

            var_name = f"T_{str(s).replace('.', '_')}_{str(d).replace('.', '_')}"

            flow_vars[(s, d)] = LpVariable(var_name, lowBound=0, cat='Integer')

            try:
                route_coords, route_distance = obtenir_itineraire_rue(
                    G_roads, lat_s, lon_s, lat_d, lon_d
                )
            except:
                route_coords = []
                route_distance = dist

            distances[(s, d)] = route_distance
            itineraries[(s, d)] = route_coords

            # ====================================================
            # 🔥 NOUVELLE LOGIQUE DE COÛT (LOCAL FIRST)
            # ====================================================

            poids_distance = route_distance + (route_distance ** 2 / 5)

            if route_distance > 5.0:
                poids_distance *= 10

            costs.append(flow_vars[(s, d)] * poids_distance)

    # ============================================================
    # OBJECTIF
    # ============================================================

    prob += lpSum(costs)

    # ============================================================
    # CONTRAINTES SURPLUS
    # ============================================================

    for s in surplus_nodes:
        vars_s = [flow_vars[(s, d)] for d in deficit_nodes if (s, d) in flow_vars]
        if vars_s:
            prob += lpSum(vars_s) <= G.nodes[s]['flow_balance']

    # ============================================================
    # CONTRAINTES DEFICIT
    # ============================================================

    for d in deficit_nodes:
        vars_d = [flow_vars[(s, d)] for s in surplus_nodes if (s, d) in flow_vars]
        if vars_d:
            prob += lpSum(vars_d) <= abs(G.nodes[d]['flow_balance'])

    # ============================================================
    # BONUS : encourager flux global
    # ============================================================

    prob += -1000 * lpSum(flow_vars.values())

    # ============================================================
    # RÉSOLUTION
    # ============================================================

    print("   Résolution du problème...")

    prob.solve(PULP_CBC_CMD(msg=0))

    transferts = []
    distance_totale = 0

    if LpStatus[prob.status] == "Optimal":

        for (s, d), var in flow_vars.items():

            qty = int(value(var))

            if qty <= 0:
                continue

            transferts.append({
                "source": s,
                "destination": d,
                "quantity": qty,
                "distance_km": round(distances[(s, d)], 2),
                "itinerary": itineraries[(s, d)]
            })

            distance_totale += distances[(s, d)] * qty

    print(f"   ✅ {len(transferts)} transferts optimisés.")
    print(f"   🚚 Distance totale pondérée : {distance_totale:.2f} km")

    return transferts, distance_totale


# ============================================================
# CARTE
# ============================================================

def creer_carte_focus_trajets(G: nx.Graph, transferts: list, path_sortie: str):

    import folium

    print("\n-> Création carte trajets...")

    lats = [d["latitude"] for _, d in G.nodes(data=True) if "latitude" in d]
    lons = [d["longitude"] for _, d in G.nodes(data=True) if "longitude" in d]

    m = folium.Map(location=[np.mean(lats), np.mean(lons)], zoom_start=13)

    for t in transferts:

        coords = t.get("itinerary", [])

        if len(coords) < 2:
            s = G.nodes[t["source"]]
            d = G.nodes[t["destination"]]
            coords = [
                [s["latitude"], s["longitude"]],
                [d["latitude"], d["longitude"]]
            ]

        folium.PolyLine(
            coords,
            weight=5,
            color="#27ae60",
            opacity=0.8,
            tooltip=f"Déplacer {t['quantity']} vélos"
        ).add_to(m)

        folium.Marker(
            coords[0],
            icon=folium.Icon(color="blue", icon="arrow-up")
        ).add_to(m)

        folium.Marker(
            coords[-1],
            icon=folium.Icon(color="red", icon="arrow-down")
        ).add_to(m)

    m.save(path_sortie)

    print(f"   ✅ Carte sauvegardée : {path_sortie}")