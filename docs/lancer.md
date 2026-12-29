# Lancer le projet et ajouter une baie

[Retour au README](../README.md)

## Lancer une simulation

Il faut Python 3 et une carte graphique, ou à défaut Mesa (rendu sur processeur, beaucoup plus lent). La mise au point s'est faite sous Ubuntu 24.04. Prévoir environ 2,4 Go de mémoire vive par processus à Santander.

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
sudo apt install libegl1 libegl-dev      # si « libEGL.so not loaded » s'affiche

cd zones/santander                       # ou zones/coruna
../../venv/bin/python ../../code/serie.py nav5 300 1 essai
```

Les arguments sont la version (`nav5`), la durée du calcul en secondes, la graine du hasard et le nom du résultat. Le programme se lance **depuis le dossier d'une zone**, car il y lit la carte et le monde. Chaque trajet fini ajoute une ligne à l'écran, et tout est enregistré dans `essai_1.json`.

Réglages utiles, à placer devant la commande :

| Variable | Effet |
|---|---|
| `FAUX=1` | Remplace les images par des distances calculées avec des erreurs. Plus rapide sans carte graphique, mais plus facile pour le bateau. |
| `HAUT=3` | Avec `FAUX=1`, rend invisibles les rives de moins de 3 m. |
| `CLOIN=9` | Retire la correction des rives plates. |
| `__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json` | Force l'utilisation d'une carte NVIDIA. |

Pour résumer une série : `../../venv/bin/python ../../code/bilan.py essai`.

## Contenu du dépôt

| Dossier | Contenu |
|---|---|
| `code/` | Simulation et algorithme (détail ci-dessous) |
| `zones/` | Pour chaque baie : cadre GPS (`geo.json`), extrait d'OpenStreetMap (`cote_osm.geojson`), carte du bateau (`water.png`), côte réelle (`water_mdt.png`) et monde 3D (`monde/`) |
| `resultats/` | Résultats bruts de tous les trajets avec images présentés ici |
| `outils/` | Fabrication de la carte et du monde simulé, figures du README |
| `docs/media/` | Illustrations |

| Fichier | Rôle |
|---|---|
| `rendu.py` | Dessine ce que voient les caméras |
| `vision.py`, `vision3.py` | Mesurent les distances dans les paires d'images |
| `loc_fusion.py`, `fuse2.py` | Cherchent la position dans toute la baie |
| `nav.py` | Physique du bateau, calcul de route, première navigation en 2D |
| `nav3.py`, `nav4.py`, `nav5.py` | Trajet complet, trois versions successives |
| `serie.py`, `bilan.py` | Lancent et résument des séries |

`nav5.py` est la version à utiliser. Elle s'appuie sur les fichiers précédents, qu'il faut donc garder.

## Ajouter une autre baie

1. **Choisir le cadre.** Créer `zones/ma_baie/geo.json` sur le modèle des deux autres. `X0` et `Y0` sont le coin nord-ouest en coordonnées Web Mercator (EPSG:3857), `merc_per_px` la taille d'un pixel dans ce système, et `m_per_px` sa taille réelle : `merc_per_px` × cosinus de la latitude, soit environ 3,7 m ici. `taille` est la largeur et la hauteur en pixels, `eau` un point situé en mer, sous la forme [ligne, colonne].
2. **Fabriquer la carte du bateau**, depuis ce dossier. Cette étape marche partout dans le monde :
   ```bash
   ../../venv/bin/pip install pyarrow requests shapely
   ../../venv/bin/python ../../outils/carte_osm.py --telecharge
   ```
   Si Overture Maps a retiré la version indiquée en haut du programme, la remplacer par une version plus récente.
3. **Fabriquer le monde simulé** avec `../../outils/monde_ign.py`, depuis le même dossier. Ses données ne couvrent que l'Espagne : ailleurs, il faut une autre source de relief et de photos.

Vérifier ensuite la carte à l'œil, surtout là où la mer se retire : une vasière absente d'OpenStreetMap devient de l'eau pour le bateau.

Les données téléchargées gardent leur licence : voir [DONNEES.md](../DONNEES.md).
