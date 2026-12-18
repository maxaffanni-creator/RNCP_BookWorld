import pandas as pd
import numpy as np
import sqlite3
from contextlib import closing
import requests
from bs4 import BeautifulSoup
import re
import random
from datetime import datetime
import time
import os
from dotenv import load_dotenv

# Fonctions dédiées au scraping

def fetch_data_from_web(url):
    '''
    Renvoie la soupe, ou None en cas d'erreur
    '''
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Erreur {response.status_code} lors de la récupération de {url}")
            return None
        
        return BeautifulSoup(response.content, "html.parser")
    
    except Exception as e:
        print(f"Une erreur est survenue : {e}")
        return None

def get_book_category(book_url):
    """
    Prend l'URL d'un livre, récupère sa page et extrait la catégorie.
    """
    try:
        book_response = requests.get(book_url, timeout=10)                    
        book_soup = BeautifulSoup(book_response.content, "html.parser")        
        breadcrumb = book_soup.find("ul", class_="breadcrumb")
        all_crumbs = breadcrumb.find_all("li")
        category_name = all_crumbs[-2].text.strip()
        
        return category_name

    except Exception as e:
        print(f"Erreur lors de l'accès à {book_url}: {e}")
        return "Erreur"


# Fonction principale du pipeline

def run_pipeline():
    # ------------------------------------------------------------
    # 1. Import du csv contenant les données de commandes

    df_orders = pd.read_csv("base_de_donnees_bookworld.csv")
    df_orders["order_date"] = pd.to_datetime(df_orders["order_date"])

    # ------------------------------------------------------------
    # 2. Import de la base de données SQLite

    # 2. Import de la base de données SQLite
    conn = sqlite3.connect("bookworld_reference.db")
    df_acq_costs = pd.read_sql_query("SELECT channel_code, channel_name, acquisition_cost_gbp FROM channels", conn)
    df_vat_rates = pd.read_sql_query("SELECT country_code, country_name, vat_rate, currency_code FROM countries WHERE region = 'Europe' AND country_code != 'GB'", conn)
    df_category_margin = pd.read_sql_query("SELECT category_name, margin_rate FROM category_rules", conn)
    conn.close()

    # ------------------------------------------------------------
    # 3. Scrapping web

    url = "https://books.toscrape.com/"
    soup = fetch_data_from_web(url)
    print(f'Démarrage du scrapping, veuillez patienter...')

    # 3.1 Sécurité : Vérification de la soup, ou arrêt du pipeline si la soup est None
    if soup is None:
        raise Exception("Impossible de récupérer les données de la page web.\nFin du pipeline.")

    # 3.2 Extraction des données des livres
    main_soup = soup.find_all("article", class_="product_pod")
    titles = [pod.find("h3").find("a")["title"] for pod in main_soup if pod.find("h3").find("a")]
    prices = [pod.find("p", class_="price_color").text.strip("£") for pod in main_soup if pod.find("p", class_="price_color")]

    # 3.3 Récupération des catégories des livres
    categories = []
    for pod in main_soup:
        rel_url = pod.select_one("h3 a[href]")["href"]
        full_url = f"{url}{rel_url}"
        categories.append(get_book_category(full_url))
        time.sleep(1)

    # 3.4 Concaténation des données scrappées dans un DataFrame
    df_books = pd.DataFrame({
        "title": titles,
        "price": prices,
        "category": categories
    })
    df_books["price"] = df_books["price"].astype(float)

    # ------------------------------------------------------------
    # 4. Taux de change via l'API https://frankfurter.dev/fr/
    
    # 4.1 Définition de la plage temporelle des dates de commandes
    earliest = df_orders["order_date"].min()
    latest = df_orders["order_date"].max()

    # 4.2 Création de l'url de requêtage de l'API
    url_api_base = "https://api.frankfurter.dev/v2/rates?base=GBP&quotes=EUR"
    url_api_full = f"{url_api_base}&from={earliest.strftime('%Y-%m-%d')}&to={latest.strftime('%Y-%m-%d')}"

    # 4.3 Récupération des données + sécurité (erreur de connexion ou mauvaise réponse)
    try:
        api_response = requests.get(url_api_full, timeout=10)
        api_response.raise_for_status()
        response = api_response.json()
        calendar_rates = pd.DataFrame(response)
        calendar_rates['date'] = pd.to_datetime(calendar_rates['date'], format="%Y-%m-%d")
    except (requests.exceptions.RequestException, ValueError) as exc:
        raise RuntimeError(f"Échec de la récupération des taux : {exc}") from exc

    # ------------------------------------------------------------
    # 5. Amélioration de la table df_vat_rates (à compléter, et remplacer par les taux de TVA spécifiques aux livres)

    # 5.1 Taux via l'API https://vatlayer.com/
    load_dotenv()                                                # Charge le fichier .env
    API_KEY = os.environ.get("VATLAYER_API_KEY")                 # Charge la clé API VATlayer depuis le fichier
    if not API_KEY:
        raise RuntimeError("Clé VATLAYER_API_KEY absente du fichier .env.\nFin du pipeline.")
    VAT_URL = "https://api.apilayer.net/vatlayer/rate_list"      # URL de l'API pour récupérer les taux de TVA en une requête
    VAT_COUNTRIES = df_orders["country_code"].unique().tolist()  # Liste des pays pour lesquels on a besoin du taux

    vat_books = []
    missing_countries = []
    try:
        response = requests.get(VAT_URL, params={"access_key": API_KEY}, timeout=10)
        response.raise_for_status()
        data = response.json()

        if not data.get("success", True):
            raise ValueError(f"Erreur API VATlayer : {data.get('error')}")

        all_rates = data.get("rates", {})

        for country_code in VAT_COUNTRIES:
            infos = all_rates.get(country_code)
            if not infos:
                missing_countries.append(country_code)  # Pays introuvable : signalé après la boucle
                continue

            standard_rate = infos.get("standard_rate")
            book_rate = None

            # --- La clé "books..." varie selon les pays : on la repère par son contenu --- 
            for category, rate in (infos.get("reduced_rates") or {}).items():
                if "book" in category.lower():
                    book_rate = rate
                    break

            # --- Applique le taux standard uniquement si aucun taux réduit n'a été trouvé --- 
            final_book_rate = book_rate if book_rate is not None else standard_rate

            vat_books.append({
                "country_code": country_code,
                "country_name": infos.get("country_name"),
                "standard_rate": standard_rate,
                "books_vat_rate": final_book_rate,
            })
    except (requests.exceptions.RequestException, ValueError) as e:
        raise RuntimeError(f"Échec de la récupération des taux de TVA : {e}\nFin du pipeline.") from e

    # --- Sécurité : sans taux, les commandes de ces pays disparaîtraient du mart sans prévenir ---
    if missing_countries:
        raise RuntimeError(f"Pays absents de la réponse VATlayer : {missing_countries}\nFin du pipeline.")

    df_api_vat_books = pd.DataFrame(vat_books)

    # 5.2 Ajout d'une colonne currency_code avec EUR pour chaque ligne
    df_api_vat_books["currency_code"] = "EUR"

    # 5.3 Remplacement de l'ancienne table par la nouvelle (Ajout NL et TVA réduite applicable)
    df_vat_rates = df_api_vat_books.copy()

    # ------------------------------------------------------------
    # 6. RGPD et pseudonymisation

    # 6.1 Création d'une clé unique pour chaque client
    cle = (df_orders['customer_first_name'].str.strip().str.lower()
       + '|'
       + df_orders['customer_last_name'].str.strip().str.lower())

    codes, uniques = pd.factorize(cle)

    # 6.2 Attribution d'un nombre aléatoire base 36 (ex: '7K2QA')
    tirage = random.SystemRandom().sample(range(36**5), len(uniques)) # tirage sans remise
    ids = np.array([np.base_repr(x, 36).zfill(5) for x in tirage])    # base 36 de 5 caractères
    df_orders['customer_id'] = ids[codes]                             # attribution du nombre aléatoire
    df_orders = df_orders.drop(columns=['customer_first_name', 'customer_last_name'])

    # ------------------------------------------------------------
    # 7. Aggrégations et KPI

    # 7.1 Jointures
    # --- ajout du taux de TVA --- 
    df_kpi = df_orders.merge(
        df_vat_rates[['country_code', 'country_name', 'books_vat_rate']],
        on='country_code',
        how='left')
    # --- ajout du coût d'acquisition --- 
    df_kpi = df_kpi.merge(
        df_acq_costs[['channel_code', 'acquisition_cost_gbp']], 
        on='channel_code',
        how='left')
    # --- ajout du prix unitaire + catégorie pour join la marge --- 
    df_kpi = df_kpi.merge(
        df_books[['title', 'category', 'price']],
        left_on='book_name',
        right_on='title',
        how='left').drop(columns='book_name')
    df_kpi = (df_kpi
              .merge(
                  df_category_margin[['category_name', 'margin_rate']],
                  left_on='category',
                  right_on='category_name',
                  how='left')
              .assign(
                  margin_imputed=lambda m: m['margin_rate'].isna(),   # True = taux remplacé par la moyenne
                  margin_rate=lambda m: m['margin_rate'].fillna(df_category_margin['margin_rate'].mean()))
              .drop(columns='category_name'))
    # --- ajout des taux de change à la date d'encaissement --- 
    df_kpi = df_kpi.merge(
        calendar_rates[['date', 'rate']],
        left_on='order_date',
        right_on='date', 
        how='left').drop(columns='date')

    # 7.2 Table de staging : 1 ligne = 1 commande (order_id unique)
    # --- Chiffre d'affaires et TVA (GBP) ---    
    df_kpi['GBP_sales_ht'] = (df_kpi['price'] * df_kpi['quantity']
                              * (1 - df_kpi['discount_rate']))
    df_kpi['GBP_vat_collected'] = df_kpi['GBP_sales_ht'] * df_kpi['books_vat_rate'] / 100 # exprimé en points (20.00 = 20 %) -> /100
    df_kpi['GBP_sales_ttc'] = df_kpi['GBP_sales_ht'] + df_kpi['GBP_vat_collected']

    # --- Marge (GBP) : coût d'acquisition appliqué une fois par commande ---
    df_kpi['GBP_gross_margin'] = ((df_kpi['price'] * df_kpi['quantity'] * df_kpi['margin_rate'])
                                  - (df_kpi['price'] * df_kpi['quantity'] * df_kpi['discount_rate']))
    df_kpi['GBP_net_margin'] = df_kpi['GBP_gross_margin'] - df_kpi['acquisition_cost_gbp']

    # --- Conversion GBP -> EUR au taux de la date de la commande ---
    for col in ['sales_ht', 'vat_collected', 'sales_ttc', 'gross_margin', 'net_margin']:
        df_kpi[f'EUR_{col}'] = df_kpi[f'GBP_{col}'] * df_kpi['rate']

    # --- Schéma final de la table de staging ---
    stg_orders = (df_kpi
        .rename(columns={
            'price': 'unit_price_gbp',
            'books_vat_rate': 'vat_rate_pct',
            'rate': 'gbp_eur_rate'})
        [[
            'order_id', 'order_date', 'customer_id' ,
            'country_code', 'country_name', 'channel_code',
            'title', 'category',
            'quantity', 'unit_price_gbp', 'discount_rate',
            'vat_rate_pct', 'margin_rate', 'margin_imputed', 'acquisition_cost_gbp', 
            'gbp_eur_rate','GBP_sales_ht', 'GBP_vat_collected', 'GBP_sales_ttc',
            'GBP_gross_margin', 'GBP_net_margin',
            'EUR_sales_ht', 'EUR_vat_collected', 'EUR_sales_ttc',
            'EUR_gross_margin', 'EUR_net_margin',
        ]])

    # 7.3 Agrégation par pays (MART)
    sales_by_country = (stg_orders
        .groupby(['country_code', 'country_name'])
        .agg(
            total_quantity=('quantity', 'sum'),
            total_orders=('order_id', 'count'),
            total_sales_gbp=('GBP_sales_ht', 'sum'),
            total_margin_gbp=('GBP_net_margin', 'sum'),
            total_sales_eur=('EUR_sales_ht', 'sum'),
            total_margin_eur=('EUR_net_margin', 'sum'))
        .round(2)
        .reset_index()
        .sort_values(by='country_name', ascending=False))

    # ------------------------------------------------------------
    # 8. Exports vers db (SQLite)

    # 8.1 Liste des exports à effectuer
    # --- .copy() pour ne pas modifier les DataFrames d'origine lors de la conversion des dates ---
    tables_a_exporter = {
        # --- Sources (Silver) ---
        'orders': df_orders.copy(),
        'acquisition_costs': df_acq_costs.copy(),
        'category_margin': df_category_margin.copy(),
        'vat_rates': df_vat_rates.copy(),
        'books': df_books.copy(),
        'calendar_rates': calendar_rates.copy(),
        # --- Staging ---
        'stg_orders': stg_orders.copy(),
        # --- Mart ---
        'mart_sales_by_country': sales_by_country.copy(),
        }

    # 8.2 Colonnes date à convertir : datetime64 -> texte ISO "YYYY-MM-DD"
    date_cols = {
        'orders': ['order_date'],
        'stg_orders': ['order_date'],
        'calendar_rates': ['date'],
    }

    for table, cols in date_cols.items():
        for col in cols:
            tables_a_exporter[table][col] = (
                pd.to_datetime(tables_a_exporter[table][col])
                .dt.strftime('%Y-%m-%d'))

    # 8.3 Exports et fermeture
    with closing(sqlite3.connect('BW.db')) as conn:
      with conn:
        for nom_table, df in tables_a_exporter.items():
          df.to_sql(nom_table, conn, if_exists='replace', index=False)

    print("Export de BW.db terminé avec succès.")

    # ------------------------------------------------------------


if __name__ == "__main__" :
    run_pipeline()
    print("pipeline.py s'est exécuté avec succès !")





        








    