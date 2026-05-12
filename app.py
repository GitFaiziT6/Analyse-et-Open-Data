# app.py

from flask import Flask, render_template
from flask_apscheduler import APScheduler

from datetime import datetime
import os
import main
import sqlite3
import time

# ============================================================
# INITIALISATION FLASK
# ============================================================

app = Flask(__name__)

# ============================================================
# PLANIFICATEUR
# ============================================================

scheduler = APScheduler()

# ============================================================
# CONFIGURATION
# ============================================================

DOSSIER_CARTES = os.path.join("static", "cartes")

FICHIER_OFFLINE = "offline.html"
IMAGE_OFFLINE = "offline.png"

CACHE_TTL = 600  # 10 minutes

# ============================================================
# VARIABLE GLOBALE
# ============================================================

derniere_maj = "En attente..."

# ============================================================
# MISE À JOUR AUTOMATIQUE
# ============================================================

def task_mise_a_jour():

    global derniere_maj

    print("\n================================================")
    print("🔄 MISE À JOUR AUTOMATIQUE DES CARTES")
    print("================================================")

    try:
        main.main()

        derniere_maj = datetime.now().strftime("%H:%M:%S")

        print(f"\n✅ MISE À JOUR TERMINÉE À {derniere_maj}")

    except Exception as e:
        print(f"\n❌ ERREUR : {e}")

# ============================================================
# NETTOYAGE CACHE
# ============================================================

def nettoyer_cache():

    maintenant = time.time()

    if not os.path.exists(DOSSIER_CARTES):
        return

    for f in os.listdir(DOSSIER_CARTES):

        chemin = os.path.join(DOSSIER_CARTES, f)

        try:
            if os.path.isfile(chemin):

                if os.path.getmtime(chemin) < maintenant - CACHE_TTL:
                    os.remove(chemin)

        except Exception as e:
            print(f"⚠️ Erreur suppression {f} : {e}")

# ============================================================
# RÉCUPÉRATION CARTES (CACHE)
# ============================================================

def recuperer_cartes_recentes():

    nettoyer_cache()

    if not os.path.exists(DOSSIER_CARTES):
        os.makedirs(DOSSIER_CARTES)

    files = [
        f for f in os.listdir(DOSSIER_CARTES)
        if f.endswith(".html") or f.endswith(".png")
    ]

    files.sort(
        key=lambda x: os.path.getmtime(
            os.path.join(DOSSIER_CARTES, x)
        ),
        reverse=True
    )

    return {

        "centralite": next(
            (f for f in files if "centralite" in f.lower()),
            FICHIER_OFFLINE
        ),

        "communautes": next(
            (f for f in files if "communautes" in f.lower()),
            FICHIER_OFFLINE
        ),

        "graphe": next(
            (f for f in files if "graphe_abstrait" in f.lower()),
            IMAGE_OFFLINE
        ),

        "heatmap": next(
            (f for f in files if "heatmap" in f.lower()),
            FICHIER_OFFLINE
        ),

        "desequilibre": next(
            (f for f in files if "desequilibre" in f.lower()),
            FICHIER_OFFLINE
        ),

        "transferts": next(
            (f for f in files if "transferts" in f.lower()),
            FICHIER_OFFLINE
        ),

        "trajets": next(
            (
                f for f in files
                if "trajet" in f.lower()
                or "focus" in f.lower()
            ),
            FICHIER_OFFLINE
        )
    }

# ============================================================
# ROUTE HOME
# ============================================================

@app.route("/")
def index():

    latest_maps = recuperer_cartes_recentes()

    return render_template(
        "index.html",
        maps=latest_maps,
        last_update=derniere_maj
    )

# ============================================================
# ROUTE CACHE → DB
# ============================================================

@app.route('/carte/<type_carte>')
def servir_carte(type_carte):

    # 1. CACHE LOCAL
    if os.path.exists(DOSSIER_CARTES):

        cartes_locales = [
            f for f in os.listdir(DOSSIER_CARTES)
            if type_carte in f
        ]

        if cartes_locales:

            latest = max(
                cartes_locales,
                key=lambda x: os.path.getmtime(
                    os.path.join(DOSSIER_CARTES, x)
                )
            )

            return render_template(f"cartes/{latest}")

    # 2. DB FALLBACK
    try:
        conn = sqlite3.connect("velib_data.db")
        c = conn.cursor()

        c.execute("""
            SELECT contenu
            FROM cartes_archive
            WHERE type=?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (type_carte,))

        result = c.fetchone()
        conn.close()

        if result:
            return result[0]

        return "Aucune donnée disponible (DB et Cache vides)."

    except Exception as e:
        return f"Erreur serveur : {e}"

# ============================================================
# API SIMPLE DB
# ============================================================

@app.route('/get_map/<type_carte>')
def get_map(type_carte):

    try:
        conn = sqlite3.connect('velib_data.db')
        c = conn.cursor()

        c.execute("""
            SELECT contenu
            FROM cartes_archive
            WHERE type=?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (type_carte,))

        data = c.fetchone()
        conn.close()

        if data:
            return data[0]

        return "Carte non trouvée"

    except Exception as e:
        return f"Erreur serveur : {e}"

# ============================================================
# ROUTE HISTORIQUE INTELLIGENTE
# ============================================================

@app.route('/get_map_historique/<type_carte>/<date_choisie>')
def get_map_historique(type_carte, date_choisie):

    try:
        date_obj = datetime.strptime(date_choisie, '%Y-%m-%d').date()
        aujourdhui = datetime.now().date()

        # ---------------------------
        # FUTUR
        # ---------------------------
        if date_obj > aujourdhui:
            return f"""
                <div style='color:white;text-align:center;margin-top:50px;font-family:sans-serif;'>
                    <h2 style='color:#e74c3c;'>🚀 Voyage dans le temps ?</h2>
                    <p>Pas de données pour le {date_choisie}.<br>Revenez plus tard.</p>
                </div>
            """

        conn = sqlite3.connect("velib_data.db")
        c = conn.cursor()

        # ---------------------------
        # PREMIÈRE DATE DISPONIBLE
        # ---------------------------
        c.execute("SELECT MIN(timestamp) FROM cartes_archive")
        premiere_date_str = c.fetchone()[0]

        if premiere_date_str:
            premiere_date = datetime.strptime(premiere_date_str, '%Y-%m-%d %H:%M:%S').date()

            if date_obj < premiere_date:
                conn.close()
                return f"""
                    <div style='color:white;text-align:center;margin-top:50px;font-family:sans-serif;'>
                        <h2 style='color:#f1c40f;'>🕰️ Archive indisponible</h2>
                        <p>Début des données : {premiere_date.strftime('%d/%m/%Y')}<br>
                        Pas de données pour {date_choisie}.</p>
                    </div>
                """

        # ---------------------------
        # RECHERCHE NORMALE
        # ---------------------------
        query = """
            SELECT contenu
            FROM cartes_archive
            WHERE type=?
            AND timestamp LIKE ?
            ORDER BY timestamp DESC
            LIMIT 1
        """

        c.execute(query, (type_carte, f"{date_choisie}%"))
        result = c.fetchone()
        conn.close()

        if result:
            return result[0]

        # ---------------------------
        # TROU DE DONNÉES
        # ---------------------------
        return f"""
            <div style='color:white;text-align:center;margin-top:50px;font-family:sans-serif;'>
                <h2 style='color:#95a5a6;'>🕳️ Donnée manquante</h2>
                <p>Aucune donnée pour {date_choisie}.<br>
                Serveur peut-être hors ligne ce jour-là.</p>
            </div>
        """

    except Exception as e:
        return f"<p style='color:white;'>Erreur système : {e}</p>"
    
@app.route('/get_status')
def get_status():
    global derniere_maj
    return {"last_update": derniere_maj}

# ============================================================
# LANCEMENT
# ============================================================

if __name__ == '__main__':

    scheduler.add_job(
        id='Update_Job',
        func=task_mise_a_jour,
        trigger='interval',
        seconds=120
    )

    scheduler.start()

    print("\n🚀 GÉNÉRATION INITIALE...")
    task_mise_a_jour()

    app.run(
        debug=False,
        port=5000
    )