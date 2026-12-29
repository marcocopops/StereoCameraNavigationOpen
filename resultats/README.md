# Résultats bruts

`coruna_*.json` et `santander_*.json` : les 25 trajets faits avec la carte OpenStreetMap, avec images. Le nombre est la graine du hasard, celle à donner à `serie.py` pour refaire les mêmes départs.

Chaque trajet contient notamment `res` (fin du trajet), `fin` (distance réelle au but, en mètres), `start`, `goal` et `end` (positions en pixels de la carte), `err` (erreur de position à chaque pas, en mètres), `log` (positions réelles), `n_tours` (tours d'horizon) et `ev` (repérage au départ, positions rivales, changements d'avis).

Un trajet est réussi si `res` vaut `arrive` et si `fin` est inférieur à 100. Résumé d'une série : `python code/bilan.py resultats/santander`.
