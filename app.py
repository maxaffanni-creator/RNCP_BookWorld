from flask import Flask, jsonify, request
import pandas as pd
import sqlite3
from contextlib import closing
import os
from dotenv import load_dotenv

app = Flask(__name__)
app.json.ensure_ascii = False

load_dotenv()                          # Charge le fichier .env une seule fois
API_KEY = os.environ["BW_API_KEY"]     # Plante au démarrage si la clé manque

@app.route("/health", methods=["GET"])
def health_check():
    try:
        with closing(sqlite3.connect("file:BW.db?mode=ro", uri=True)) as conn:
            conn.execute("SELECT 1 FROM mart_sales_by_country LIMIT 1") # Vérifie la connexion à la base de données, sans la charger
        return jsonify({"status": "ok", "database": "ok"})
    except sqlite3.Error as e:
        return jsonify({"status": "error", "database": str(e)}), 503
    
@app.before_request
def check_token():
    if request.path != "/health" and request.args.get("token") != API_KEY:
        return jsonify({"error": "Accès refusé : token manquant ou invalide"}), 401

@app.route("/sales-by-country", methods=["GET"])
def get_sales_region():
    conn = sqlite3.connect("BW.db")
    kpis = pd.read_sql("SELECT * FROM mart_sales_by_country", conn)
    conn.close()

    country = request.args.get("country")

    if country:
        kpis = kpis[kpis['country_code'] == country]
    
    return jsonify(kpis.to_dict(orient="records")) 

if __name__ == "__main__":
    app.run(debug=True)         # debug pour modifier sans relancer le serveur