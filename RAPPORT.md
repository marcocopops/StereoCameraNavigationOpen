# Se repérer en mer avec deux caméras et une carte libre

*Rapport d'étape, 29 décembre 2026. Tout ce qui suit est simulé.*

**La question :** un bateau posé n'importe où près d'une côte peut-il trouver sa position sans GPS, puis rejoindre seul des coordonnées données, avec seulement deux caméras et une carte libre ?

**La réponse, en simulation et par mer plate : oui, le plus souvent.**

- Avec la carte OpenStreetMap, **25 trajets sur 25** finissent à moins de 100 m du but. C'est encore peu d'essais.
- Avec une première carte, sur beaucoup plus d'essais : **96 %** à La Corogne, où l'algorithme a été mis au point. À Santander, lieu jamais vu, d'abord **65 %**, puis **85 %** après une correction générale.
- Les échecs viennent surtout des **rives très plates**, que les caméras voient mal.
- **Rien n'a encore été testé sur l'eau.** La houle, le roulis et la marée ne sont pas simulés, et le déplacement du bateau n'est pas encore mesuré dans les images.

## 1. Le principe

Le bateau regarde la forme de la côte autour de lui, puis cherche l'endroit de la carte d'où l'on verrait la même chose.

```mermaid
flowchart TD
  A[Deux images prises au même instant] --> B[Distance de la côte dans chaque direction]
  C[OpenStreetMap] --> D[Carte : terre ou eau]
  B --> E[Recherche dans toute la baie]
  D --> E
  E --> F[Position et cap]
  F --> G[Route qui évite la terre]
  G --> H[Avancer de 60 m et regarder à nouveau]
  H --> B
```

**Deux cartes bien séparées.** Le *monde simulé* est construit avec le relief et les photos aériennes de l'IGN espagnol : c'est ce que voient les caméras. La *carte du bateau* vient uniquement d'OpenStreetMap. Le bateau n'a jamais accès au monde simulé, sinon le test n'aurait pas de valeur.

**Pas de réseau de neurones.** Tout repose sur de la vision et de l'optimisation classiques, en Python avec OpenCV, NumPy, SciPy et Numba.

### Le bateau simulé

| Élément | Valeur |
|---|---|
| Caméras | 2 caméras 4K parallèles, champ de 60° |
| Écart entre les caméras | 2 m |
| Hauteur au-dessus de l'eau | 3 m |
| Vitesse | 2,5 m/s (5 nœuds), au moteur |
| Observation | une paire d'images vers l'avant tous les 60 m, un tour d'horizon complet (6 vues) environ tous les 600 m |
| Défauts simulés | bruit d'image, différence de luminosité, caméras mal alignées (0,05° typique), courant jusqu'à 0,3 m/s, erreurs sur le déplacement mesuré |

## 2. Comment ça marche

### Mesurer les distances

Un même point de la côte n'apparaît pas exactement au même endroit dans les deux images. Plus il est proche, plus le décalage est grand. L'erreur augmente avec le carré de la distance :

| Distance | Erreur typique, caméras parfaitement alignées |
|---|---|
| 500 m | 19 m |
| 1 km | 75 m |
| 2 km | 300 m |

Écarter les caméras réduit cette erreur, de près comme de loin. **Leur alignement compte encore plus :** un défaut de 0,05° ajoute environ 110 m d'erreur à 500 m. Le bateau le corrige en continu grâce à la mer proche. Comme il connaît la hauteur des caméras, il sait à quelle distance se trouve chaque ligne d'eau de l'image, et peut en déduire le défaut.

### Trouver sa position au départ

1. Le bateau fait un tour d'horizon et obtient une distance pour chacun des 360 degrés.
2. Il compare ce profil à celui qu'on verrait depuis chaque point d'une grille couvrant toute la baie, pour 180 caps possibles.
3. Il avance de 300 m et recommence. Il lui faut au moins quatre tours d'horizon, car deux endroits différents peuvent se ressembler.
4. Il ne part que si deux recherches successives donnent le même endroit.

Avec images, sur 614 essais à La Corogne, un tour d'horizon place le bateau à moins de 100 m dans 59 % des cas, et quatre tours dans 87 %.

### Suivre sa position en route

Un filtre à particules fait avancer 600 positions possibles et garde celles qui expliquent le mieux les images. La route est calculée par l'algorithme A*, avec une marge par rapport à la côte.

À chaque tour d'horizon, le bateau refait une recherche dans toute la baie. S'il trouve une autre position plausible, il **la suit en parallèle sans l'adopter**. Il ne change d'avis que si cette rivale explique nettement mieux l'ensemble des images depuis plusieurs observations.

### Fabriquer la carte

La carte part des surfaces d'OpenStreetMap : mer, rivières et lagunes d'un côté ; rochers, îlots, digues, plages et vasières de l'autre. Le programme dessine les premières, efface les secondes, et ne garde que l'eau reliée à la baie.

![Des données OpenStreetMap à la carte du bateau](docs/media/carte.png)

## 3. Ce que nous avons mesuré

Un trajet est réussi si le bateau annonce son arrivée à moins de 100 m du but. Départs et buts sont tirés au hasard, à plus de 1,5 km l'un de l'autre.

### Avec la carte OpenStreetMap

| | La Corogne | Santander |
|---|---|---|
| Trajets réussis | **15 sur 15** | **10 sur 10** |
| Borne basse de l'intervalle de confiance à 95 % | 80 % | 72 % |
| Écart médian au but, à l'arrivée | 22 m | 37 m |
| Plus grand écart | 50 m | 72 m |
| Tours d'horizon par trajet (médiane) | 12 | 15,5 |

![Tous les trajets faits avec la carte OpenStreetMap](docs/media/trajets.png)

Dans deux trajets à La Corogne, le repérage de départ était faux de plus de 5 km. Le suivi des positions rivales l'a corrigé en route.

### Avec la première carte

La mise au point s'est faite avec une carte tirée de captures d'écran, qui n'est pas dans ce dépôt, pas plus que les fichiers de ces séries. Les chiffres sont donnés pour l'histoire du projet.

| Série | Trajets réussis |
|---|---|
| La Corogne, version 3 | 125 sur 167 (75 %) |
| La Corogne, version 4 | 131 sur 147 (89 %) |
| La Corogne, version 5 | 137 sur 142 (96 %) |
| Santander, version 5 figée | 46 sur 71 (65 %) |
| Santander, version 5 corrigée, départs nouveaux | 62 sur 73 (85 %) |

Les 96 % de La Corogne sont un peu optimistes : 6 de ces départs ont servi à régler la version 5.

### Qualité de la carte

À La Corogne, la côte tirée d'OpenStreetMap est à 4 m de la côte IGN en médiane, et 75 % du tracé est à moins de 11 m. À Santander, l'écart médian est de 11 m, mais un quart du tracé s'écarte de plus de 89 m : de grands bancs de sable, à sec dans le monde simulé, sont de l'eau dans OpenStreetMap.

## 4. Le test de Santander

La version 5 a été figée, puis lancée à Santander sans aucun réglage. Résultat, avec la première carte : **65 % au lieu de 96 %.**

**La cause principale : les rives plates.** 18 des 25 échecs se trouvaient près de rives de moins de 3 m de relief. Les caméras ne distinguent pas ces rives et mesurent les collines derrière. Le bateau croit alors la côte plus loin qu'elle n'est, et cherche sa position ailleurs.

**La correction :** une mesure plus *lointaine* que la carte peut simplement signifier « rive trop basse pour être vue », alors qu'une mesure plus *proche* est un vrai désaccord. Le programme pénalise donc moins les premières. Cette règle ne contient rien de propre à Santander. Sur les mêmes départs, les changements de position en route sont passés de 51, dont 29 mauvais, à 3, dont 1 mauvais.

## 5. Ce que nous avons appris

1. **Un tour d'horizon est indispensable au départ.** Une seule vue de 60° ne suffit pas, et plusieurs tours pris en avançant lèvent presque toutes les hésitations entre deux endroits semblables.
2. **Une mauvaise position au départ provoque les pires échecs.** Avec la version 3, les 4 échouages et l'arrivée à 5,8 km du but venaient tous de là. D'où la double vérification avant de partir.
3. **Changer d'avis trop vite est aussi dangereux que se tromper.** Dans la version 4, des bateaux bien repérés se sont crus soudain ailleurs. Suivre plusieurs positions en parallèle a été plus sûr que choisir tout de suite.
4. **Un score de confiance ne suffit pas.** Parmi les 389 repérages les plus sûrs d'eux, 10 étaient gravement faux.
5. **La mer est une source d'information et un piège.** Elle permet de corriger l'alignement des caméras, mais des vagues lointaines ont d'abord été prises pour la côte.
6. **« Je ne sais pas » doit rester distinct de « il n'y a rien ».** Confondre le bord de la carte avec la mer ouverte, ou une rive invisible avec une rive lointaine, a causé une grande partie des erreurs.
7. **Un seul lieu ne prouve rien.** Les 96 % de La Corogne cachaient une faiblesse que Santander a montrée tout de suite.

## 6. Limites

Ces points sont absents de la simulation et peuvent changer les résultats :

- **Les mouvements du bateau.** La mer est plate et les caméras restent parfaitement horizontales. C'est sans doute la plus grande différence avec un zodiac.
- **Les tours d'horizon.** Le bateau en fait 12 par trajet à La Corogne et 15 ou 16 à Santander (médianes), soit plus de 2 par kilomètre. La simulation prend leurs six vues au même instant, sans compter le temps ni la dérive d'une vraie rotation.
- **Le déplacement entre deux observations.** Il est calculé avec des erreurs ajoutées (3 % sur la distance, 0,45° sur le cap à chaque pas), pas mesuré dans les images.
- **La marée.** La carte montre un seul trait de côte, alors que la baie de Santander découvre de grands bancs de sable et de vase, qu'OpenStreetMap ne signale pas tous.
- **La lumière et la météo.** Ni brume, ni contre-jour, ni pluie, ni embruns.
- **Les autres bateaux.**
- **Le décor.** Le relief est réel, mais la hauteur des arbres et des bâtiments est approximative.
- **La profondeur.** Le bateau évite la terre et certains rochers bas, mais il ne connaît pas les hauts-fonds.

Ce prototype ne doit donc pas servir à naviguer.

## 7. Et ensuite

1. **Mesurer la ligne d'eau (en cours).** Plus la ligne où l'eau touche la rive est basse sous l'horizon, plus la rive est proche. Cela fonctionne même sans relief, et vise directement les échecs restants.
2. **Ajouter une petite centrale inertielle** à la simulation, avec les mouvements du bateau. La mesure de la ligne d'eau dépend beaucoup de l'inclinaison des caméras.
3. **Mesurer le déplacement dans les images** au lieu de le simuler.
4. **Réduire le nombre de tours d'horizon**, contraignants pour un vrai bateau.
5. **Rejouer La Corogne et Santander** avec images, sur des départs nouveaux.
6. **Passer au réel** sur un zodiac à moteur, par mer plate et avec un GPS à bord pour mesurer l'erreur. Le matériel reste à étudier.

---

Pour relancer les simulations ou ajouter une autre baie, voir [ce guide](docs/lancer.md). Sources et licences des données : [DONNEES.md](DONNEES.md).
