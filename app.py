from flask import Flask, jsonify, request
import pandas as pd
import sqlite3

app = Flask(__name__)
app.json.ensure_ascii = False

@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok"})
    
@app.before_request
def check_token():
    if request.path != "/health" and request.args.get("token") != "123456":
        return jsonify({"error": "Accès refusé : token manquant ou invalide"})

@app.route("/sales-by-country", methods=["GET"])
def get_sales_region():
    conn = sqlite3.connect("BW.db")
    kpis = pd.read_sql("SELECT * FROM sales_by_country", conn)
    conn.close()

    country = request.args.get("country")

    if country:
        kpis = kpis[kpis['country_code'] == country]
    
    return jsonify(kpis.to_dict(orient="records")) 

if __name__ == "__main__":
    app.run(debug=True)         # debug pour modifier sans relancer le serveur