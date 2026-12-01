# BookWorld – Pipeline ETL et API de KPI par pays

Pipeline Python qui consolide les ventes de livres (CSV), des tables de
référence (SQLite), des données web (scraping) et deux API externes (TVA,
taux de change) dans une base SQLite, exposée ensuite par une API Flask.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `pipeline.py` | Extraction, nettoyage, pseudonymisation, KPI, export vers `BW.db` |
| `app.py` | API Flask qui expose la table `sales_by_country` |
| `requirements.txt` | Dépendances Python |
| `.env.exemple` | Modèle du fichier de configuration (clé API) |

## Prérequis

- Python [version]
- Une clé gratuite [VATlayer](https://vatlayer.com/)

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

1. Copier `.env.exemple` en `.env`.
2. Renseigner la clé : `VATLAYER_API_KEY=votre_cle`.

## Données d'entrée (non versionnées)

Placer à côté de `pipeline.py` :

- `base_de_donnees_bookworld.csv` : commandes (contient des données personnelles, donc non publié) ;
- `bookworld_reference.db` : tables de référence (canaux, pays, catégories).

## Lancement

```bash
python pipeline.py      # génère BW.db (environ [x] secondes, scraping inclus)
python app.py           # lance l'API sur http://127.0.0.1:5000
```

## API

| Route | Description |
|---|---|
| `/health` | Vérifie que le service répond (sans token) |
| `/sales-by-country?token=...` | KPI de tous les pays |
| `/sales-by-country?token=...&country=FR` | KPI d'un pays |

Le token est un mécanisme simplifié propre à cet exercice, pas adapté à la production.

