# Erratum : calcul de la marge brute (v1.1)

**Date :** 18/12/2026 · **Version corrigée :** v1.1 · **Version rendue :** v1.0-rendu

## Ce qui était faux
Dans `pipeline.py` (table de staging, section 7.2), la marge brute était calculée
sur le CA **après** remise :
`marge brute = prix × quantité × (1 − remise) × taux de marge`
Cela revenait à supposer que le coût d'achat du livre baisse avec la remise,
et sous-estimait le coût réel des remises.

## Correction
Le coût d'achat est fixe (calculé sur le prix catalogue) : la remise sort
entièrement de la marge.
`marge brute = prix × quantité × (taux de marge − remise)`
Le CA HT, la TVA et la conversion en euros sont inchangés.

## Impact
| Indicateur | Avant | Après |
|---|---|---|
| Marge brute totale | 7 197 € | 5 207 € |
| Marge nette totale | 6 356 € | 4 365 € |
| Remises / coût d'acquisition | 3.34 × | 3.34 × |
| Commandes à marge nette négative | 4 | 34 |

## Éléments du rapport concernés
Page 3, section 5 : "Choix de nettoyage et d’agrégation"
Modification des formule, et changement d'hypothèse :

*Formules, par commande.*

- *CA HT = prix × quantité × (1 − remise)*
- *TVA collectée = CA HT × taux de TVA des livres du pays du client (information, non déduite du CA)*
- *CA TTC = CA HT + TVA collectée*
- *Marge brute = prix × quantité × (taux de marge de la catégorie − remise)*
- *Marge nette = marge brute − coût d'acquisition*
- *Valeur en EUR = valeur en GBP × taux de change du jour de la commande*

*Hypothèses : le prix scrapé est considéré comme hors taxes (la TVA est ajoutée au panier du client selon son pays : ce n'est pas un revenu de l'entreprise), le coût d'acquisition s'applique une fois par commande (et non par unité), et le coût d'achat des livres est fixe (calculé sur le prix catalogue) : la remise est donc entièrement déduite de la marge. Les arrondis ne sont faits qu'à l'agrégation finale (deux décimales).*


## Pourquoi l'hypothèse a changé
En construisant l'arbre de KPI du dashboard : la décomposition de la marge par
commande a montré que la remise n'était pas soustraite du taux de marge.