# BookWorld — Pipeline de données et API

Projet Python de traitement des commandes BookWorld. Le pipeline enrichit les données de ventes avec des informations de livres, de TVA et de taux de change, calcule des indicateurs par pays, puis les enregistre dans une base SQLite. Une API Flask permet ensuite de consulter ces résultats.

## Fonctionnalités

- Lecture des commandes depuis `base_de_donnees_bookworld.csv`
- Lecture des données de référence depuis `bookworld_reference.db`
- Récupération des livres et catégories depuis [Books to Scrape](https://books.toscrape.com/)
- Récupération des taux de change GBP/EUR depuis [Frankfurter](https://frankfurter.dev/)
- Enrichissement des taux de TVA via VATlayer
- Pseudonymisation des noms de clients dans les données exportées
- Calcul et export des ventes par pays dans `BW.db`
- API Flask pour consulter les ventes par pays

## Fichiers principaux

- `pipeline.py` : collecte, enrichissement, calcul et export des données
- `app.py` : API Flask
- `base_de_donnees_bookworld.csv` : données de commandes en entrée
- `bookworld_reference.db` : base de référence contenant les canaux, pays et règles de marge
- `BW.db` : base de résultats produite par le pipeline

## Prérequis

- Python 3.9 ou supérieur
- Une connexion Internet pour les appels aux services externes

## Installation

Depuis le dossier du projet, créez un environnement virtuel et installez les dépendances :

```bash
python -m venv .venv
```

Activez-le sous Windows :

```powershell
.venv\Scripts\Activate.ps1
```

Puis installez les bibliothèques nécessaires :

```bash
pip install pandas numpy requests beautifulsoup4 flask
```

## Exécuter le pipeline

Vérifiez que `base_de_donnees_bookworld.csv` et `bookworld_reference.db` se trouvent dans le dossier courant, puis lancez :

```bash
python pipeline.py
```

Le pipeline crée ou remplace les tables suivantes dans `BW.db` :

- `orders`
- `acquisition_costs`
- `category_margin`
- `vat_rates`
- `books`
- `calendar_rates`
- `sales_by_country`

Le scraping consulte les pages de livres une par une et inclut une pause entre les requêtes. Son exécution peut donc prendre un certain temps.

## Démarrer l’API

Après avoir exécuté le pipeline et généré `BW.db`, démarrez le serveur :

```bash
python app.py
```

L’application démarre par défaut en mode debug sur le serveur de développement Flask. Elle ne doit pas être exposée telle quelle en production.

### Routes disponibles

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/health` | Vérifie que l’API répond ; ne nécessite pas de token |
| `GET` | `/sales-by-country` | Renvoie les ventes agrégées par pays ; nécessite un token |

Exemples, avec le token configuré pour votre environnement :

```text
http://127.0.0.1:5000/health
http://127.0.0.1:5000/sales-by-country?token=<TOKEN>
http://127.0.0.1:5000/sales-by-country?token=<TOKEN>&country=FR
```

Le filtre `country` utilise le code pays, par exemple `FR`.

## Sécurité et données

- Ne publiez pas de clés d’API ni de tokens dans le dépôt. Utilisez des variables d’environnement et révoquez toute clé qui aurait déjà été publiée.
- Le token actuel de l’API est défini directement dans le code : remplacez cette configuration avant toute publication ou utilisation partagée.
- L’application Flask est configurée en mode debug ; désactivez ce mode et utilisez un serveur adapté avant tout déploiement.
- Le pipeline supprime les prénoms et noms des commandes exportées et leur attribue des identifiants pseudonymisés. Cela ne garantit pas, à lui seul, l’anonymisation complète des données.
- Vérifiez que vous êtes autorisé à publier les fichiers CSV et bases SQLite du projet. Selon leur contenu, préférez ne pas versionner les données et les ajouter à `.gitignore`.

## Limites connues

- Les catégories et prix des livres proviennent du scraping du site Books to Scrape et peuvent ne pas correspondre exactement aux données de commandes.
- Les jointures entre commandes et livres reposent sur le nom du livre.
- Le pipeline dépend de services externes ; une indisponibilité ou une modification de leur API peut interrompre son exécution.
- Les fichiers de base de données générés peuvent être régénérés en exécutant le pipeline.

## Licence

À compléter selon la licence choisie pour le projet.