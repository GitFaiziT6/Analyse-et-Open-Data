import sqlite3
from datetime import datetime

DB_NAME = "velib_data.db"

# ============================================================
# INITIALISATION DB
# ============================================================

def initialiser_db():

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # ========================================================
    # TABLE ANALYSES NUMÉRIQUES
    # ========================================================

    c.execute('''
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            rayon REAL,
            transferts_count INTEGER,
            distance_totale REAL
        )
    ''')

    # ========================================================
    # TABLE CARTES (VERSION PRINCIPALE)
    # ========================================================

    c.execute('''
        CREATE TABLE IF NOT EXISTS cartes_archive (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            contenu TEXT,
            timestamp TEXT
        )
    ''')

    conn.commit()
    conn.close()

    print("✅ Base de données initialisée")

# ============================================================
# SAUVEGARDE CARTE (VERSION PRINCIPALE)
# ============================================================

def sauvegarder_carte(type_carte, contenu_html):

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        c.execute(
            '''
            INSERT INTO cartes_archive (type, contenu, timestamp)
            VALUES (?, ?, ?)
            ''',
            (type_carte, contenu_html, timestamp)
        )

        conn.commit()

        # Vérification simple : insertion réussie
        if c.lastrowid:
            success = True
        else:
            print(f"⚠️ Problème : la carte n'a pas été insérée correctement ({type_carte})")
            success = False

    except Exception as e:
        conn.rollback()
        print(f"❌ Erreur lors de la sauvegarde de la carte ({type_carte}) : {e}")
        success = False

        # ici tu peux déclencher un "panneau d'alerte" côté UI si besoin
        # ex: logger / websocket / flag global / endpoint status

    finally:
        conn.close()

    return success

# ============================================================
# COMPATIBILITÉ ANCIENNE VERSION
# ============================================================

def sauvegarder_en_db(type_carte, contenu_html):
    """
    Alias rétrocompatible avec ancienne version.
    """
    return sauvegarder_carte(type_carte, contenu_html)

# ============================================================
# SAUVEGARDE ANALYSES NUMÉRIQUES
# ============================================================

def sauvegarder_analyse(rayon, transferts_count, distance_totale):

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute(
        '''
        INSERT INTO analyses (timestamp, rayon, transferts_count, distance_totale)
        VALUES (?, ?, ?, ?)
        ''',
        (timestamp, rayon, transferts_count, distance_totale)
    )

    conn.commit()
    conn.close()

    print(f"📊 Analyse sauvegardée (rayon {rayon} km)")

# ============================================================
# RÉCUPÉRATION DERNIÈRE CARTE
# ============================================================

def recuperer_derniere_carte(type_carte):

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute(
        '''
        SELECT contenu
        FROM cartes_archive
        WHERE type = ?
        ORDER BY timestamp DESC
        LIMIT 1
        ''',
        (type_carte,)
    )

    data = c.fetchone()
    conn.close()

    return data[0] if data else None

# ============================================================
# LISTE DES CARTES PAR TYPE
# ============================================================

def recuperer_historique(type_carte, limit=10):

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute(
        '''
        SELECT contenu, timestamp
        FROM cartes_archive
        WHERE type = ?
        ORDER BY timestamp DESC
        LIMIT ?
        ''',
        (type_carte, limit)
    )

    data = c.fetchall()
    conn.close()

    return data

# À la fin de database.py
def verifier_et_reparer_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Cette commande crée la table seulement si elle n'existe pas
    c.execute('''CREATE TABLE IF NOT EXISTS cartes_archive
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  type TEXT, 
                  contenu TEXT,
                  timestamp TEXT)''')
    conn.commit()
    conn.close()
    print("✅ Vérification de la structure de la base de données terminée.")

# On force la vérification à chaque import du module
verifier_et_reparer_db()