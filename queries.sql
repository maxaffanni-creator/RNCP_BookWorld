/* queries.sql
    
    Requêtes d'extraction sur la base de référence : bookworld_reference.db
    Ces requêtes sont celles utilisées dans pipeline.py (étape 2 : import SQLite).
    Les tables sont des dimensions ; la jointure avec la table de faits
    (sales_raw.csv) est réalisée ensuite côté Python.*/


/* Requête 1 : coûts d'acquisition par canal (enrichissement)
    Table : channels
    But   : récupérer le coût d'acquisition (en GBP) associé à chaque canal de
            vente, pour pouvoir le soustraire à chaque vente ensuite.
    Join  : se fera sur channel_code */

SELECT
    channel_code,
    channel_name,
    acquisition_cost_gbp
FROM channels;

/* Requête 2 : taux de TVA des pays européens (requête avec filtre)
    Table : countries
    But   : récupérer les taux de TVA des pays d'Europe uniquement (nos ventes
            sont exclusivements réalisées en Europe et hors GB).
            Le filtre limite l'extraction aux pays utiles au pipeline.
    Join  : se fera sur country_code */

SELECT
    country_code,
    country_name,
    vat_rate,
    currency_code
FROM countries
WHERE region = 'Europe'
  AND country_code != 'GB';


/* Requête 3 : taux de marge par catégorie (enrichissement)
    Table : category_rules
    But   : récupérer la règle de marge applicable à chaque catégorie de livres,
            pour calculer la marge des ventes.
    Join  : via category_name. */

SELECT
    category_name,
    margin_rate
FROM category_rules;