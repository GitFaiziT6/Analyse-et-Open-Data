# scripts/dashboard.py

import os
import base64


# ============================================================
# 1. EMBED HTML
# ============================================================

def embed_html(path: str):
    """
    Charge un fichier HTML et l'intègre dans une iframe Base64.
    """

    if not os.path.exists(path):

        return f"""
        <div style="
            text-align:center;
            padding-top:150px;
            color:red;
            font-size:20px;
        ">
            Erreur : fichier introuvable<br>
            <b>{os.path.basename(path)}</b>
        </div>
        """

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    encoded = base64.b64encode(
        content.encode("utf-8")
    ).decode("utf-8")

    return f"""
    <iframe
        src="data:text/html;base64,{encoded}"
        width="100%"
        height="750px"
        style="
            border:none;
            border-radius:12px;
            background:white;
        "
    ></iframe>
    """


# ============================================================
# 2. EMBED PNG
# ============================================================

def embed_png_base64(path: str):
    """
    Encode une image PNG en Base64.
    """

    if not os.path.exists(path):
        return ""

    with open(path, "rb") as f:

        encoded = base64.b64encode(
            f.read()
        ).decode("utf-8")

    return f"data:image/png;base64,{encoded}"


# ============================================================
# 3. GÉNÉRATION DASHBOARD
# ============================================================

def generer_dashboard(
    fichier_sortie: str,
    carte_centralite: str,
    carte_communautes: str,
    graphe_abstrait_png: str,
    heatmap_html: str,
    desequilibre_html: str,
    transferts_html: str,
    carte_focus_trajets: str
):
    """
    Génère le dashboard opérationnel Vélib.
    """

    print("-> Génération du Dashboard Global...")

    # ========================================================
    # Image PNG du graphe
    # ========================================================

    graphe_src = embed_png_base64(
        graphe_abstrait_png
    )

    # ========================================================
    # HTML COMPLET
    # ========================================================

    html_content = f"""
<!DOCTYPE html>

<html lang="fr">

<head>

    <meta charset="UTF-8">

    <title>Dashboard Opérationnel Vélib</title>

    <style>

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', sans-serif;
            display: flex;
            background: #ecf0f1;
            overflow: hidden;
        }}

        /* ====================================================
           SIDEBAR
        ==================================================== */

        #sidebar {{
            width: 290px;
            height: 100vh;
            background: #2c3e50;
            color: white;
            padding: 20px;
            position: fixed;
            left: 0;
            top: 0;
            overflow-y: auto;
            box-shadow: 2px 0 10px rgba(0,0,0,0.2);
        }}

        #sidebar h1 {{
            font-size: 24px;
            margin-bottom: 8px;
            text-align: center;
        }}

        #sidebar p {{
            text-align: center;
            font-size: 13px;
            color: #bdc3c7;
            margin-bottom: 25px;
        }}

        .menu-section {{
            margin-bottom: 20px;
        }}

        .menu-section h3 {{
            font-size: 13px;
            color: #95a5a6;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .nav-btn {{
            display: block;
            width: 100%;
            padding: 13px 15px;
            margin-bottom: 8px;

            background: transparent;
            border: none;

            color: #ecf0f1;
            text-align: left;

            cursor: pointer;
            border-radius: 8px;

            transition: all 0.2s ease;
            font-size: 15px;
        }}

        .nav-btn:hover {{
            background: #34495e;
            transform: translateX(3px);
        }}

        .nav-btn.active {{
            background: #1abc9c;
            color: white;
            font-weight: bold;
        }}

        /* ====================================================
           CONTENT
        ==================================================== */

        #content {{
            margin-left: 290px;
            width: calc(100% - 290px);
            height: 100vh;
            overflow-y: auto;
            padding: 25px;
        }}

        .tab-content {{
            display: none;
            animation: fadeIn 0.3s ease-in-out;
        }}

        .tab-content.active {{
            display: block;
        }}

        @keyframes fadeIn {{
            from {{
                opacity: 0;
                transform: translateY(5px);
            }}

            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        /* ====================================================
           CARD
        ==================================================== */

        .card {{
            background: white;
            border-radius: 14px;
            padding: 20px;
            margin-bottom: 25px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        }}

        .card h2 {{
            color: #2c3e50;
            margin-bottom: 18px;
            font-size: 28px;
        }}

        .card p {{
            color: #7f8c8d;
            margin-bottom: 20px;
        }}

        /* ====================================================
           IFRAMES
        ==================================================== */

        iframe {{
            width: 100%;
            height: 750px;
            border: none;
            border-radius: 12px;
            background: white;
        }}

        /* ====================================================
           IMAGE
        ==================================================== */

        .graph-image {{
            width: 100%;
            border-radius: 12px;
            border: 1px solid #dcdde1;
        }}

    </style>

</head>

<body>

    <!-- ====================================================
         SIDEBAR
    ===================================================== -->

    <div id="sidebar">

        <h1>🚲 Vélib Dashboard</h1>

        <p>
            Supervision & optimisation logistique
        </p>

        <!-- ============================================= -->
        <!-- ANALYSES -->
        <!-- ============================================= -->

        <div class="menu-section">

            <h3>Analyses Réseau</h3>

            <button
                class="nav-btn active"
                onclick="showTab('centralite', this)"
            >
                📊 Centralité
            </button>

            <button
                class="nav-btn"
                onclick="showTab('communautes', this)"
            >
                🏘️ Communautés
            </button>

            <button
                class="nav-btn"
                onclick="showTab('graphe', this)"
            >
                🧠 Graphe abstrait
            </button>

            <button
                class="nav-btn"
                onclick="showTab('heatmap', this)"
            >
                🔥 Heatmap
            </button>

        </div>

        <!-- ============================================= -->
        <!-- RÉÉQUILIBRAGE -->
        <!-- ============================================= -->

        <div class="menu-section">

            <h3>Rééquilibrage</h3>

            <button
                class="nav-btn"
                onclick="showTab('desequilibre', this)"
            >
                ⚖️ Déséquilibre
            </button>

            <button
                class="nav-btn"
                onclick="showTab('transferts', this)"
            >
                🚚 Transferts optimaux
            </button>

            <button
                class="nav-btn"
                onclick="showTab('focus_trajets', this)"
            >
                🛣️ Ordres de trajet
            </button>

        </div>

    </div>

    <!-- ====================================================
         CONTENT
    ===================================================== -->

    <div id="content">

        <!-- ====================================================
             CENTRALITÉ
        ===================================================== -->

        <div id="centralite"
             class="tab-content active">

            <div class="card">

                <h2>
                    Centralité d'intermédiarité
                </h2>

                <p>
                    Importance stratégique des stations
                    dans le réseau Vélib.
                </p>

                {embed_html(carte_centralite)}

            </div>

        </div>

        <!-- ====================================================
             COMMUNAUTÉS
        ===================================================== -->

        <div id="communautes"
             class="tab-content">

            <div class="card">

                <h2>
                    Détection de communautés
                </h2>

                <p>
                    Clusters Louvain du réseau Vélib.
                </p>

                {embed_html(carte_communautes)}

            </div>

        </div>

        <!-- ====================================================
             GRAPHE
        ===================================================== -->

        <div id="graphe"
             class="tab-content">

            <div class="card">

                <h2>
                    Graphe abstrait du réseau
                </h2>

                <p>
                    Visualisation simplifiée des connexions.
                </p>

                <img
                    src="{graphe_src}"
                    class="graph-image"
                    alt="Graphe abstrait"
                />

            </div>

        </div>

        <!-- ====================================================
             HEATMAP
        ===================================================== -->

        <div id="heatmap"
             class="tab-content">

            <div class="card">

                <h2>
                    Heatmap de densité
                </h2>

                <p>
                    Densité spatiale des stations Vélib.
                </p>

                {embed_html(heatmap_html)}

            </div>

        </div>

        <!-- ====================================================
             DÉSÉQUILIBRE
        ===================================================== -->

        <div id="desequilibre"
             class="tab-content">

            <div class="card">

                <h2>
                    Analyse du déséquilibre
                </h2>

                <p>
                    Stations en surplus et déficit.
                </p>

                {embed_html(desequilibre_html)}

            </div>

        </div>

        <!-- ====================================================
             TRANSFERTS
        ===================================================== -->

        <div id="transferts"
             class="tab-content">

            <div class="card">

                <h2>
                    Plan de transferts optimaux
                </h2>

                <p>
                    Itinéraires optimisés via OpenStreetMap.
                </p>

                {embed_html(transferts_html)}

            </div>

        </div>

        <!-- ====================================================
             FOCUS TRAJETS
        ===================================================== -->

        <div id="focus_trajets"
             class="tab-content">

            <div class="card">

                <h2>
                    Ordres opérationnels de trajet
                </h2>

                <p>
                    Vue dédiée aux équipes logistiques.
                </p>

                {embed_html(carte_focus_trajets)}

            </div>

        </div>

    </div>

    <!-- ====================================================
         SCRIPT NAVIGATION
    ===================================================== -->

    <script>

        function showTab(id, button) {{

            // ================================================
            // Masquer tous les onglets
            // ================================================

            document
                .querySelectorAll('.tab-content')
                .forEach(tab => {{
                    tab.classList.remove('active');
                }});

            // ================================================
            // Afficher l'onglet demandé
            // ================================================

            document
                .getElementById(id)
                .classList.add('active');

            // ================================================
            // Désactiver tous les boutons
            // ================================================

            document
                .querySelectorAll('.nav-btn')
                .forEach(btn => {{
                    btn.classList.remove('active');
                }});

            // ================================================
            // Activer le bouton courant
            // ================================================

            button.classList.add('active');
        }}

    </script>

</body>

</html>
"""

    # ========================================================
    # Création du dossier
    # ========================================================

    os.makedirs(
        os.path.dirname(fichier_sortie),
        exist_ok=True
    )

    # ========================================================
    # Sauvegarde du dashboard
    # ========================================================

    with open(
        fichier_sortie,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(html_content)

    print(f"-> Dashboard généré : {fichier_sortie}")