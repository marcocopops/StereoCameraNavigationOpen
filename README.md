# Navigation côtière sans GPS

**Un bateau simulé, posé n'importe où dans une baie, trouve sa position avec deux caméras et une carte OpenStreetMap, puis rejoint seul le point demandé.**

![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-vision_st%C3%A9r%C3%A9o-5C3EE8?logo=opencv&logoColor=white)
![NumPy et Numba](https://img.shields.io/badge/NumPy_+_Numba-calcul-013243?logo=numpy&logoColor=white)
![ModernGL](https://img.shields.io/badge/ModernGL-monde_3D-444444)
![Sans réseau de neurones](https://img.shields.io/badge/r%C3%A9seau_de_neurones-aucun-00897b)

![Un trajet complet : le bateau cherche sa position, la trouve, puis rejoint le but et s'arrête à 6 m](docs/media/trajet.gif)

<sub>Trajet simulé à La Corogne, en accéléré. En haut à gauche, ce que voit une caméra. À droite, la carte du bateau. **Chaque cercle bleu est un endroit où il a dû faire un tour complet sur lui-même pour se repérer : 8 fois sur ce trajet.** La position réelle (en vert) est là pour vérifier : le bateau ne la connaît pas.</sub>

- **25 trajets réussis sur 25** avec la carte OpenStreetMap : 15 sur 15 à La Corogne, 10 sur 10 à Santander. C'est encore peu d'essais, et des échecs sont à prévoir. [Tous les trajets, et ceux d'avant](#le-vrai-test--une-baie-jamais-vue)
- **Ni GPS, ni compas.** Une fois arrivé, le bateau est en général à une trentaine de mètres du but.
- **Le prix à payer :** le bateau s'interrompt souvent pour regarder tout autour de lui, 12 fois par trajet à La Corogne et 15 ou 16 fois à Santander (médianes). [Quand et pourquoi](#le-point-faible--trop-de-tours-sur-lui-même)
- Tout est simulé, par mer plate. [Ce qui n'est pas encore prouvé](#ce-qui-nest-pas-encore-prouvé)

## Comment ça marche

| 1. Voir | 2. Se repérer | 3. Naviguer |
|---|---|---|
| ![Les distances mesurées dessinent la côte autour du bateau](docs/media/voir.gif) | ![Les positions possibles se réduisent à un seul point](docs/media/chercher.gif) | ![Les distances mesurées se posent sur la carte pendant le trajet](docs/media/naviguer.gif) |
| Les deux caméras mesurent la distance de la côte dans chaque direction. | Le bateau cherche l'endroit de la carte d'où l'on verrait cette même forme de côte. | Il suit une route qui évite la terre et corrige sa position avec ce qu'il voit. |

L'idée ressemble à ce que fait un marin sans GPS : regarder la côte, la reconnaître sur la carte, puis vérifier en avançant.

## Étape 1 : fabriquer la carte du bateau

![Trois images : les données OpenStreetMap, la carte terre ou eau, et les endroits où elle se trompe](docs/media/carte.png)

La carte vient d'**OpenStreetMap**, une base libre qui couvre le monde entier. Le programme garde la mer et les rivières, puis en retire ce que le bateau doit éviter : rochers, îlots, plages et vasières. Il ne reste que deux valeurs, terre ou eau.

À La Corogne, la côte obtenue est en général à **4 m** de la côte officielle. À Santander, ci-dessus, la mer se retire sur de grands bancs de sable qu'OpenStreetMap ne signale pas tous : le bateau peut donc s'y échouer.

C'est la seule carte que le bateau possède.

## Étape 2 : mesurer les distances avec deux caméras

Les deux caméras sont à 2 m l'une de l'autre. Un même point n'apparaît donc pas au même endroit dans les deux images : **plus il est proche, plus il se décale.** Ce décalage donne la distance.

![Un rocher proche se décale de 24,5 pixels et se trouve à 272 m. La tour d'Hercule se décale de 8 pixels et se trouve à 832 m](docs/media/stereo.png)

En faisant ce calcul pour tous les pixels, on reconstruit la côte en 3D à partir des deux seules images :

![Nuage de points de la côte, calculé à partir des deux images, vu sous plusieurs angles](docs/media/nuage.gif)

<sub>Environ 550 000 points, avec leur couleur d'origine. Ce nuage complet sert à illustrer : pour naviguer, le bateau garde une seule distance par degré, ce qui suffit et va plus vite.</sub>

Les points s'étirent avec la distance, et c'est la vraie limite de la méthode : l'erreur typique est de 19 m à 500 m, mais de 75 m à 1 km et de 300 m à 2 km.

<details>
<summary>Et si les caméras sont un peu de travers ?</summary>

Un défaut d'alignement de 0,05° suffit à fausser une distance de 110 m à 500 m. Le bateau s'en rend compte grâce à la mer : il connaît la hauteur de ses caméras, donc la distance de chaque ligne d'eau dans l'image. Si la stéréo ne donne pas la même chose, l'écart révèle le défaut, et il le corrige en continu.

</details>

## Étape 3 : faire un tour d'horizon

Au départ, le bateau fait un tour sur lui-même et prend six paires d'images, une tous les 60°. Chaque point bleu est une distance mesurée. Mis ensemble, ils dessinent la forme de la baie autour de lui.

![Les six vues mises bout à bout, et les distances mesurées qui apparaissent une à une autour du bateau](docs/media/tour_horizon.gif)

## Étape 4 : retrouver cette forme sur la carte

Le programme essaie **tous les endroits de la baie, dans 180 directions possibles**, et compare à chaque fois ce que le bateau devrait voir avec ce qu'il a mesuré.

![Carte des positions possibles après un, deux, trois puis quatre tours d'horizon](docs/media/reperage.gif)

Un seul tour ne suffit pas : beaucoup de bords de côte se ressemblent. Le bateau avance donc de 300 m et recommence. Une mauvaise hypothèse ne tient pas longtemps, car elle devrait expliquer tous les tours à la fois.

| | Bonne position, à moins de 100 m |
|---|---|
| Après 1 tour d'horizon | 59 % |
| Après 4 tours d'horizon | **87 %** |

<sub>Sur 614 essais avec images à La Corogne, faits avec une première carte (voir plus bas). Le bateau ne part que si deux recherches de suite tombent d'accord.</sub>

## Étape 5 : naviguer sans se perdre

![À gauche, les distances mesurées posées sur la carte. À droite, le nuage des 600 positions possibles, qui s'étale et se resserre](docs/media/suivi.gif)

- **À gauche :** la route est calculée pour contourner la terre avec une marge. Tous les 60 m, le bateau regarde devant lui et compare avec la carte.
- **À droite :** il ne croit jamais savoir exactement où il est. Il garde **600 positions possibles**, les fait avancer avec lui et conserve celles qui collent le mieux aux images. La croix est son estimation, la flèche verte sa position réelle.
- **S'il s'est trompé de départ :** environ tous les 600 m, il refait un tour d'horizon et cherche dans toute la baie. Une autre position plausible est suivie en parallèle, et il ne change d'avis que si elle explique nettement mieux les images.

### Le point faible : trop de tours sur lui-même

Aujourd'hui, le bateau fait un tour complet :

- **au départ**, tous les 300 m, au moins quatre fois, jusqu'à savoir où il est ;
- **en route**, tous les 600 m environ, pour vérifier qu'il ne s'est pas trompé ;
- **devant un obstacle**, pour trouver un passage, et **à l'arrivée**, pour confirmer.

| Par trajet (médiane) | Tours complets | Distance parcourue |
|---|---|---|
| La Corogne | 12 | 5,0 km |
| Santander | 15,5 | 6,4 km |

C'est contraignant pour un vrai bateau, et la simulation est indulgente sur ce point : elle prend les six vues d'un tour au même instant, sans compter le temps ni les mouvements de la manœuvre. **Réduire le nombre de tours est un objectif de la suite.**

## L'ensemble

```mermaid
flowchart LR
  I["<b>Deux images 4K</b>"] --> S["<b>Distances</b><br/>une par degré<br/>OpenCV, Numba"]
  G["<b>OpenStreetMap</b>"] --> C["<b>Carte</b><br/>terre ou eau<br/>OpenCV"]
  S --> R["<b>Repérage</b><br/>toute la baie<br/>Numba, SciPy"]
  C --> R
  R --> F["<b>Suivi</b><br/>600 positions possibles<br/>filtre à particules"]
  S --> F
  F --> A["<b>Route</b><br/>évite la terre<br/>A*"]
  A --> N["<b>Avancer de 60 m</b><br/>et recommencer"]
```

## Le monde simulé

![Vue aérienne de la ría de La Corogne simulée](docs/media/monde.jpg)

<sub>Œuvre dérivée de PNOA et MDT, CC-BY 4.0 scne.es</sub>

La baie en 3D vient du **relief et des photos aériennes de l'IGN**, l'institut géographique espagnol. Les images ne sont pas parfaites, volontairement : bruit, luminosité différente entre les caméras, caméras légèrement de travers, courant.

Le bateau n'a **jamais accès à ce monde**, seulement aux images et à la carte OpenStreetMap. Sinon, le test n'aurait pas de valeur.

## Le vrai test : une baie jamais vue

L'algorithme a été mis au point à La Corogne, puis figé et lancé à Santander sans aucun réglage. La réussite est tombée de 96 % à **65 %**.

La cause principale : autour de Santander, beaucoup de rives sont très basses.

![Le regard des caméras passe au-dessus d'une rive plate et mesure la distance du relief situé derrière](docs/media/rives_plates.png)

Le bateau croyait donc la côte plus loin qu'elle ne l'est. La correction tient en une idée : **mesurer plus loin que prévu devient une erreur peu grave**, car la rive est peut-être invisible, tandis que mesurer plus près reste une vraie contradiction. Avec elle, la réussite est remontée à **85 %** sur des départs nouveaux.

Ces essais utilisaient une première carte, tirée de captures d'écran, qui n'est pas dans ce dépôt. Refaits avec la carte OpenStreetMap et de nouveaux départs, les trajets réussissent aussi :

![Tous les trajets faits avec la carte OpenStreetMap, à La Corogne et à Santander](docs/media/trajets.png)

| Réussite | Première carte | Carte OpenStreetMap |
|---|---|---|
| La Corogne | 137 sur 142 | 15 sur 15 |
| Santander | 62 sur 73 | 10 sur 10 |

<sub>Un trajet est réussi si le bateau annonce son arrivée à moins de 100 m du but. Départs et buts sont tirés au hasard. À La Corogne, la première carte a été testée avant la correction des rives plates.</sub>

**Ces nouveaux essais sont trop peu nombreux pour dire que le bateau ne se trompe plus.** À Santander, 10 réussites sur 10 restent compatibles avec un vrai taux de 72 %. Ils montrent surtout que la carte libre convient.

Dans deux trajets à La Corogne, le bateau s'est d'abord cru à plus de 5 km de sa vraie place. Il a corrigé son erreur en route, puis atteint le but.

## Les technologies

| Besoin | Technique | Outil |
|---|---|---|
| Fabriquer la carte | Surfaces d'OpenStreetMap, lues dans Overture Maps | PyArrow, Shapely, OpenCV |
| Mesurer les distances | Vision stéréo par corrélation d'images | OpenCV, Numba |
| Trouver la position | Recherche dans toute la baie, puis affinage (Nelder-Mead) | Numba, SciPy |
| Suivre la position | Filtre à particules | NumPy, Numba |
| Choisir la route | A* | Python |
| Simuler les caméras | Rendu 3D, sans écran | ModernGL (OpenGL, EGL) |
| Construire le monde | Relief et photos aériennes de l'IGN | Rasterio |

Il n'y a **aucun réseau de neurones** : chaque décision du bateau peut être rejouée et expliquée. C'est ce qui a permis de comprendre l'échec de Santander.

## Ce qui n'est pas encore prouvé

- **Rien n'a été testé sur l'eau.** La mer simulée est plate : pas de houle, de roulis ni de marée. Ce prototype ne doit pas servir à naviguer.
- **Les tours sur lui-même sont gratuits dans la simulation.** Sur l'eau, chacun prendrait du temps et ajouterait des erreurs, car le bateau dérive pendant qu'il tourne.
- **Le déplacement du bateau est supposé connu**, avec des erreurs réalistes. Il n'est pas encore mesuré dans les images.
- **Les rives plates restent le point faible.** À Santander, la plupart des derniers échecs se produisent près d'elles. La suite prévue : mesurer la distance à la ligne d'eau elle-même.
- **La carte n'a été vérifiée qu'en Espagne.** Ailleurs, OpenStreetMap peut être moins précis, ou oublier plus de bancs de sable.

## Pour aller plus loin

- [Le rapport complet](RAPPORT.md) : méthode, mesures, erreurs et suite.
- [Lancer le projet ou ajouter une baie](docs/lancer.md).
- [Les résultats bruts](resultats/README.md) des trajets.
- [Les données et leurs licences](DONNEES.md).

<sub>Code : [Apache-2.0](LICENSE). Carte : © [les contributeurs d'OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. Relief et photos aériennes : œuvre dérivée de PNOA et MDT, CC-BY 4.0 [scne.es](https://www.scne.es).</sub>
