# Navegación costera sin GPS

[English](README.md) · **Español**

**Un barco simulado, colocado en cualquier punto de una bahía, averigua su posición con dos cámaras y un mapa de OpenStreetMap, y después llega por sí solo al punto indicado.**

![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-visi%C3%B3n_est%C3%A9reo-5C3EE8?logo=opencv&logoColor=white)
![NumPy y Numba](https://img.shields.io/badge/NumPy_+_Numba-c%C3%A1lculo-013243?logo=numpy&logoColor=white)
![ModernGL](https://img.shields.io/badge/ModernGL-mundo_3D-444444)
![Sin red neuronal](https://img.shields.io/badge/red_neuronal-ninguna-00897b)

![Un trayecto completo: el barco busca su posición, la encuentra, va hacia el destino y se detiene a 6 m](docs/media/es/trip.gif)

<sub>Trayecto simulado en A Coruña, acelerado. Arriba a la izquierda, lo que ve una cámara. A la derecha, el mapa del barco. **Cada círculo azul es un lugar donde el barco tuvo que dar una vuelta completa sobre sí mismo para situarse: 8 veces en este trayecto.** La posición real (en verde) solo sirve para comprobar: el barco no la conoce.</sub>

- **25 trayectos con éxito de 25** con el mapa de OpenStreetMap: 15 de 15 en A Coruña, 10 de 10 en Santander. Todavía son pocas pruebas, y cabe esperar fallos. [Todos los trayectos, y los anteriores](#la-verdadera-prueba-una-bahía-nunca-vista)
- **Sin GPS ni brújula.** Al llegar, el barco suele estar a unos treinta metros del destino.
- **El precio a pagar:** el barco se detiene a menudo para mirar a su alrededor, 12 veces por trayecto en A Coruña y 15 o 16 en Santander (medianas). [Cuándo y por qué](#el-punto-débil-demasiadas-vueltas-completas)
- Todo está simulado, con el mar en calma. [Lo que aún no está demostrado](#lo-que-aún-no-está-demostrado)

## Cómo funciona

| 1. Ver | 2. Situarse | 3. Navegar |
|---|---|---|
| ![Las distancias medidas dibujan la costa alrededor del barco](docs/media/see.gif) | ![Las posiciones posibles se reducen a un solo punto](docs/media/es/search.gif) | ![Las distancias medidas encajan en el mapa durante el trayecto](docs/media/navigate.gif) |
| Las dos cámaras miden la distancia a la costa en todas las direcciones. | El barco busca el lugar del mapa desde el que la costa tendría esa misma forma. | Sigue una ruta que evita la tierra y corrige su posición con lo que ve. |

La idea se parece a lo que hace un marino sin GPS: mirar la costa, reconocerla en el mapa y seguir comprobando mientras avanza.

## Paso 1: crear el mapa del barco

![Tres imágenes: los datos de OpenStreetMap, el mapa de tierra o agua y los lugares donde se equivoca](docs/media/es/map.png)

El mapa procede de **OpenStreetMap**, una base de datos libre que cubre todo el mundo. El programa conserva el mar y los ríos, y elimina lo que el barco debe evitar: rocas, islotes, playas y marismas. Solo quedan dos valores, tierra o agua.

En A Coruña, la costa obtenida suele estar a **4 m** de la costa oficial. En Santander, la imagen de arriba, la marea descubre grandes bancos de arena que OpenStreetMap no siempre señala, así que el barco puede encallar en ellos.

Es el único mapa que tiene el barco.

## Paso 2: medir distancias con dos cámaras

Las dos cámaras están separadas 2 m. Por eso un mismo punto no aparece en el mismo lugar en las dos imágenes: **cuanto más cerca está, más se desplaza.** Ese desplazamiento da la distancia.

![Una roca cercana se desplaza 24,5 píxeles y está a 272 m. La Torre de Hércules se desplaza 8 píxeles y está a 832 m](docs/media/es/stereo.png)

Al repetir este cálculo con todos los píxeles, se reconstruye la costa en 3D a partir de solo dos imágenes:

![Nube de puntos de la costa, calculada a partir de las dos imágenes y vista desde varios ángulos](docs/media/point_cloud.gif)

<sub>Unos 550 000 puntos, con su color original. Esta nube completa es solo ilustrativa: para navegar, el barco guarda una única distancia por grado, que es suficiente y más rápido.</sub>

Los puntos se estiran con la distancia, y ese es el verdadero límite del método: el error típico es de 19 m a 500 m, pero de 75 m a 1 km y de 300 m a 2 km.

<details>
<summary>¿Y si las cámaras están un poco desalineadas?</summary>

Una desalineación de 0,05° basta para falsear una distancia en 110 m a 500 m. El barco lo detecta gracias al mar: conoce la altura de sus cámaras y, por tanto, la distancia de cada línea de agua de la imagen. Si la visión estéreo da otro resultado, la diferencia revela la desalineación, y el barco la corrige de forma continua.

</details>

## Paso 3: mirar alrededor

Al principio, el barco da una vuelta completa y toma seis pares de imágenes, uno cada 60°. Cada punto azul es una distancia medida. Juntos dibujan la forma de la bahía a su alrededor.

![Las seis vistas unidas, y las distancias medidas que aparecen una a una alrededor del barco](docs/media/es/full_turn.gif)

## Paso 4: encontrar esa forma en el mapa

El programa prueba **todos los lugares de la bahía, en 180 direcciones posibles**, y cada vez compara lo que el barco debería ver con lo que ha medido.

![Mapa de las posiciones posibles tras una, dos, tres y cuatro vueltas completas](docs/media/es/heatmap.gif)

Una sola vuelta no basta: muchos tramos de costa se parecen. El barco avanza entonces 300 m y vuelve a empezar. Una hipótesis equivocada no dura mucho, porque tendría que explicar todas las vueltas a la vez.

| | Posición correcta, a menos de 100 m |
|---|---|
| Tras 1 vuelta completa | 59 % |
| Tras 4 vueltas completas | **87 %** |

<sub>Sobre 614 pruebas con imágenes en A Coruña, hechas con un primer mapa (véase más abajo). El barco solo emprende la ruta cuando dos búsquedas seguidas coinciden.</sub>

## Paso 5: navegar sin perderse

![A la izquierda, las distancias medidas sobre el mapa. A la derecha, la nube de 600 posiciones posibles, que se extiende y se concentra](docs/media/es/tracking.gif)

- **A la izquierda:** la ruta se calcula para rodear la tierra con un margen. Cada 60 m, el barco mira al frente y compara con el mapa.
- **A la derecha:** nunca da por hecho que sabe exactamente dónde está. Mantiene **600 posiciones posibles**, las hace avanzar con él y favorece las que mejor encajan con las imágenes. La cruz es su estimación; la flecha verde, su posición real.
- **Si la posición inicial era errónea:** aproximadamente cada 600 m, da otra vuelta completa y busca en toda la bahía. Si aparece otra posición plausible, la sigue en paralelo, y solo cambia de opinión si explica claramente mejor las imágenes.

### El punto débil: demasiadas vueltas completas

Hoy, el barco da una vuelta completa sobre sí mismo:

- **al principio**, cada 300 m, al menos cuatro veces, hasta saber dónde está;
- **en ruta**, cada 600 m aproximadamente, para comprobar que no se ha equivocado;
- **ante un obstáculo**, para encontrar un paso, y **a la llegada**, para confirmar.

| Por trayecto (mediana) | Vueltas completas | Distancia recorrida |
|---|---|---|
| A Coruña | 12 | 5,0 km |
| Santander | 15,5 | 6,4 km |

Es una limitación seria para un barco real, y la simulación es indulgente en este punto: toma las seis vistas de una vuelta en el mismo instante, sin contar el tiempo ni los movimientos de la maniobra. **Reducir el número de vueltas es uno de los próximos objetivos.**

## El conjunto

```mermaid
flowchart LR
  I["<b>Dos imágenes 4K</b>"] --> S["<b>Distancias</b><br/>una por grado<br/>OpenCV, Numba"]
  G["<b>OpenStreetMap</b>"] --> C["<b>Mapa</b><br/>tierra o agua<br/>OpenCV"]
  S --> R["<b>Localización</b><br/>toda la bahía<br/>Numba, SciPy"]
  C --> R
  R --> F["<b>Seguimiento</b><br/>600 posiciones posibles<br/>filtro de partículas"]
  S --> F
  F --> A["<b>Ruta</b><br/>evita la tierra<br/>A*"]
  A --> N["<b>Avanzar 60 m</b><br/>y volver a empezar"]
```

## El mundo simulado

![Vista aérea de la ría de A Coruña simulada](docs/media/world.jpg)

<sub>Obra derivada de PNOA y MDT, CC-BY 4.0 scne.es</sub>

La bahía en 3D se construye con el **relieve y las fotos aéreas del IGN**, el Instituto Geográfico Nacional de España. Las imágenes son imperfectas a propósito: ruido, distinta luminosidad entre las cámaras y cámaras ligeramente desalineadas. Además, una corriente empuja el barco.

El barco **nunca tiene acceso a este mundo**, solo a las imágenes y al mapa de OpenStreetMap. De lo contrario, la prueba no tendría valor.

## La verdadera prueba: una bahía nunca vista

El algoritmo se ajustó en A Coruña; después se congeló y se ejecutó en Santander sin ningún ajuste. La tasa de éxito bajó del 96 % al **65 %**.

La causa principal: alrededor de Santander, muchas orillas son muy bajas.

![La mirada de las cámaras pasa por encima de una orilla llana y mide la distancia al relieve que hay detrás](docs/media/es/low_shores.png)

El barco creía, por tanto, que la costa estaba más lejos de lo que está. La corrección se resume en una idea: **medir más lejos de lo previsto pasa a ser un error leve**, porque quizá la orilla no se ve, mientras que medir más cerca sigue siendo una verdadera contradicción. Con ella, la tasa de éxito subió al **85 %** con puntos de partida nuevos.

Aquellas pruebas usaban un primer mapa, obtenido de capturas de pantalla, que no está en este repositorio. Repetidos con el mapa de OpenStreetMap y nuevos puntos de partida, los trayectos también salen bien:

![Todos los trayectos hechos con el mapa de OpenStreetMap, en A Coruña y Santander](docs/media/es/trips.png)

| Trayectos con éxito | Primer mapa | Mapa de OpenStreetMap |
|---|---|---|
| A Coruña | 137 de 142 | 15 de 15 |
| Santander | 62 de 73 | 10 de 10 |

<sub>Un trayecto tiene éxito si el barco anuncia su llegada a menos de 100 m del destino. Las salidas y los destinos se eligen al azar. En A Coruña, el primer mapa se probó antes de la corrección de las orillas bajas.</sub>

**Estas nuevas pruebas son demasiado pocas para afirmar que el barco ya no se equivoca.** En Santander, 10 éxitos de 10 siguen siendo compatibles con una tasa real del 72 %. Lo que muestran sobre todo es que el mapa libre es suficiente.

En dos trayectos en A Coruña, el barco creyó al principio que estaba a más de 5 km de su lugar real. Corrigió su error en ruta y alcanzó el destino.

## Las tecnologías

| Necesidad | Técnica | Herramienta |
|---|---|---|
| Crear el mapa | Superficies de OpenStreetMap, leídas en Overture Maps | PyArrow, Shapely, OpenCV |
| Medir distancias | Visión estéreo por correlación de imágenes | OpenCV, Numba |
| Encontrar la posición | Búsqueda en toda la bahía y refinamiento (Nelder-Mead) | Numba, SciPy |
| Seguir la posición | Filtro de partículas | NumPy, Numba |
| Elegir la ruta | A* | Python |
| Simular las cámaras | Renderizado 3D sin pantalla | ModernGL (OpenGL, EGL) |
| Construir el mundo | Relieve y fotos aéreas del IGN | Rasterio |

No hay **ninguna red neuronal**: cada decisión del barco se puede reproducir y explicar. Eso es lo que permitió entender el fallo de Santander.

## Lo que aún no está demostrado

- **Nada se ha probado en el agua.** El mar simulado es plano: sin oleaje, balanceo ni marea. Este prototipo no debe usarse para navegar.
- **Las vueltas completas salen gratis en la simulación.** En el agua, cada una llevaría tiempo y añadiría errores, porque el barco deriva mientras gira.
- **El desplazamiento del barco se supone conocido**, con errores realistas. Todavía no se mide en las imágenes.
- **Las orillas bajas siguen siendo el punto débil.** En Santander, con el primer mapa, la mayoría de los últimos fallos ocurrieron cerca de ellas. El siguiente paso previsto es medir la distancia a la propia línea de agua.
- **El mapa solo se ha comprobado en España.** En otros lugares, OpenStreetMap puede ser menos preciso u omitir más bancos de arena.

## Para saber más

Estos documentos están en inglés.

- [El informe completo](REPORT.md): método, mediciones, errores y próximos pasos.
- [Ejecutar el proyecto o añadir una bahía](docs/running.md).
- [Los resultados en bruto](results/README.md) de los trayectos.
- [Los datos y sus licencias](DATA.md).

<sub>Código: [Apache-2.0](LICENSE). Mapa: © [colaboradores de OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. Relieve y fotos aéreas: obra derivada de PNOA y MDT, CC-BY 4.0 [scne.es](https://www.scne.es).</sub>
