# BookWorld – Pipeline ETL et API de KPI par pays

Pipeline Python qui consolide les ventes de livres (CSV), des tables de référence (SQLite), des données web (scraping) et deux API externes (TVA, taux de change) dans une base SQLite organisée en couches (sources nettoyées, staging, mart), exposée ensuite par une API Flask.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `pipeline.py` | Extraction, nettoyage, pseudonymisation, calcul des KPI, export vers `BW.db` |
| `app.py` | API Flask qui expose la table `mart_sales_by_country` |
| `queries.sql` | Requêtes SQL d'extraction sur `bookworld_reference.db` |
| `schema.sql` | Schéma de `BW.db` (instructions `CREATE TABLE`) |
| `schema_visuel.png` | Schéma visuel des tables de `BW.db` et de leurs liens |
| `rapport_maxime_affanni.pdf` | Rapport du projet |
| `requirements.txt` | Dépendances Python |
| `.env.exemple` | Modèle du fichier de configuration (clé VATlayer et token de l'API) |
| `.gitignore` | Liste blanche : seuls les fichiers ci-dessus sont versionnés |

## Base de données produite (`BW.db`)

| Couche | Table | Contenu |
| --- | --- | --- |
| Sources (Silver) | `orders` | Commandes pseudonymisées (`customer_id`, sans nom ni prénom) |
| Sources (Silver) | `acquisition_costs` | Coût d'acquisition par canal |
| Sources (Silver) | `category_margin` | Taux de marge par catégorie |
| Sources (Silver) | `vat_rates` | TVA standard et taux réduit applicable aux livres, par pays |
| Sources (Silver) | `books` | Titre, prix et catégorie des livres (scraping) |
| Sources (Silver) | `calendar_rates` | Taux de change quotidien GBP → EUR |
| Staging | `stg_orders` | Une ligne par commande, avec chaque étape du calcul (GBP et EUR) |
| Mart | `mart_sales_by_country` | KPI agrégés par pays |

Les dates sont exportées au format texte `YYYY-MM-DD`.

![Schéma de la base BW.db](schema_visuel.png)

## Règles de calcul (par commande, dans `stg_orders`)

- **CA HT** = prix unitaire × quantité × (1 − remise). Le prix du site scrapé est considéré comme hors taxes.
- **TVA collectée** = CA HT × taux de TVA applicable aux livres dans le pays du client. Elle est conservée à titre d'information et n'est pas déduite du CA.
- **CA TTC** = CA HT + TVA collectée.
- **Marge brute** = CA HT × taux de marge de la catégorie. Si la catégorie n'a pas de taux, on applique la moyenne des taux connus.
- **margin_imputed** = 'True' quand la catégorie n'a pas de taux de marge et que la moyenne a été appliquée.
- **Marge nette** = marge brute − coût d'acquisition du canal (appliqué une fois par commande).
- **Montants en EUR** = montants en GBP × taux de change du jour de la commande.

La table `mart_sales_by_country` agrège par pays les quantités, le nombre de commandes, le CA HT et la marge nette, en GBP et en EUR.

## Prérequis

- Python 3.11 ou supérieur
- Une clé gratuite [VATlayer](https://vatlayer.com/)

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

1. Copier `.env.exemple` en `.env`.
2. Renseigner la clé VATlayer : `VATLAYER_API_KEY=votre_cle`.
3. Choisir le token d'accès à l'API Flask : `BW_API_KEY=votre_token`. C'est cette valeur qu'il faudra passer dans l'URL (`?token=votre_token`). L'API refuse de démarrer si cette variable est absente.

> **Note de sécurité** : une clé VATlayer figurait en dur dans le commit initial. Elle a été révoquée et n'est plus valide. La clé est désormais lue depuis le fichier `.env`, qui n'est pas versionné.

## Données d'entrée (non versionnées)

Placer à côté de `pipeline.py` :

- `base_de_donnees_bookworld.csv` : commandes (contient des données personnelles, donc non publié) ;
- `bookworld_reference.db` : tables de référence (canaux, pays, catégories).

## Lancement

```bash
python pipeline.py      # génère BW.db (le scraping fait une pause d'une seconde par livre)
python app.py           # lance l'API sur http://127.0.0.1:5000
```

## API

| Route | Description |
| --- | --- |
| `/health` | Vérifie que le service répond et que la table `mart_sales_by_country` est lisible (sans token) : 200 si tout va bien, 503 si la base ou la table est absente |
| `/sales-by-country?token=...` | KPI de tous les pays |
| `/sales-by-country?token=...&country=FR` | KPI d'un pays |

La réponse est un JSON avec, pour chaque pays : `country_code`, `country_name`, `total_quantity`, `total_orders`, `total_sales_gbp`, `total_margin_gbp`, `total_sales_eur` et `total_margin_eur` (CA HT et marge nette).

Le token attendu est la valeur de `BW_API_KEY` dans `.env` (`123456` dans `.env.exemple`, pour la démonstration). Un token manquant ou invalide renvoie une erreur 401. C'est un mécanisme simplifié, pas adapté à la production.
