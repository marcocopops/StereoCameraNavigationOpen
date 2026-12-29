# Finding your position at sea with two cameras and an open map

*Progress report, 29 December 2026. Everything below is simulated.*

**The question:** can a boat dropped anywhere near a coast find its position without GPS, then reach given coordinates on its own, with only two cameras and an open map?

**The answer, in simulation and on a flat sea: yes, most of the time.**

- With the OpenStreetMap map, **25 trips out of 25** end less than 100 m from the goal. That is still a small number of trials.
- With a first map, over many more trials: **96%** in A Coruña, where the algorithm was tuned. In Santander, a place never seen before, first **65%**, then **85%** after a general fix.
- The failures mostly come from **very low shores**, which the cameras see poorly.
- **Nothing has been tested on the water yet.** Swell, roll and tide are not simulated, and the boat's motion is not measured in the images yet.

## 1. The principle

The boat looks at the shape of the coast around it, then searches for the place on the map from which it would see the same thing.

```mermaid
flowchart TD
  A[Two images taken at the same instant] --> B[Distance to the coast in every direction]
  C[OpenStreetMap] --> D[Map: land or water]
  B --> E[Search over the whole bay]
  D --> E
  E --> F[Position and heading]
  F --> G[Route that avoids land]
  G --> H[Move 60 m and look again]
  H --> B
```

**Two clearly separate maps.** The *simulated world* is built from the terrain data and aerial photos of the Spanish IGN: it is what the cameras see. The *boat's map* comes only from OpenStreetMap. The boat never has access to the simulated world, otherwise the test would be worthless.

**No neural network.** Everything relies on classical vision and optimisation, in Python with OpenCV, NumPy, SciPy and Numba.

### The simulated boat

| Item | Value |
|---|---|
| Cameras | 2 parallel 4K cameras, 60° field of view |
| Distance between the cameras | 2 m |
| Height above the water | 3 m |
| Speed | 2.5 m/s (5 knots), under engine |
| Observation | one pair of images ahead every 60 m, one full turn (6 views) about every 600 m |
| Simulated flaws | image noise, brightness difference, misaligned cameras (0.05° typical), current up to 0.3 m/s, errors on the measured motion |

## 2. How it works

### Measuring distances

The same point on the coast does not appear at exactly the same place in the two images. The closer it is, the larger the shift. The error grows with the square of the distance:

| Distance | Typical error, perfectly aligned cameras |
|---|---|
| 500 m | 19 m |
| 1 km | 75 m |
| 2 km | 300 m |

Moving the cameras apart reduces this error, at short and long range alike. **Their alignment matters even more:** a misalignment of 0.05° adds about 110 m of error at 500 m. The boat corrects it continuously thanks to the nearby sea. Since it knows the height of the cameras, it knows how far away each row of water in the image is, and can work out the misalignment.

### Finding the position at the start

1. The boat turns full circle and gets one distance for each of the 360 degrees.
2. It compares this profile with the one it would see from each point of a grid covering the whole bay, for 180 possible headings.
3. It moves 300 m forward and starts again. It needs at least four full turns, because two different places can look alike.
4. It only sets off once two searches in a row give the same place.

With images, over 614 trials in A Coruña, one full turn places the boat within 100 m in 59% of cases, and four turns in 87%.

### Tracking the position on the way

A particle filter moves 600 possible positions along and keeps those that best explain the images. The route is computed with the A* algorithm, with a margin from the coast.

At each full turn, the boat searches the whole bay again. If it finds another plausible position, it **tracks it in parallel without adopting it**. It only changes its mind if that rival explains all the images clearly better over several observations.

### Building the map

The map starts from OpenStreetMap areas: sea, rivers and lagoons on one side; rocks, islets, breakwaters, beaches and mudflats on the other. The program draws the former, erases the latter, and keeps only the water connected to the bay.

![From OpenStreetMap data to the boat's map](docs/media/map.png)

## 3. What we measured

A trip is successful if the boat announces its arrival less than 100 m from the goal. Starts and goals are drawn at random, more than 1.5 km apart.

### With the OpenStreetMap map

| | A Coruña | Santander |
|---|---|---|
| Successful trips | **15 out of 15** | **10 out of 10** |
| Lower bound of the 95% confidence interval | 80% | 72% |
| Median distance to the goal, on arrival | 22 m | 37 m |
| Largest distance | 50 m | 72 m |
| Full turns per trip (median) | 12 | 15.5 |

![All the trips made with the OpenStreetMap map](docs/media/trips.png)

On two trips in A Coruña, the starting position was wrong by more than 5 km. Tracking the rival positions corrected it on the way.

### With the first map

The tuning was done with a map taken from screenshots, which is not in this repository, and neither are the files of those series. The figures are given for the history of the project.

| Series | Successful trips |
|---|---|
| A Coruña, version 3 | 125 out of 167 (75%) |
| A Coruña, version 4 | 131 out of 147 (89%) |
| A Coruña, version 5 | 137 out of 142 (96%) |
| Santander, version 5 frozen | 46 out of 71 (65%) |
| Santander, version 5 fixed, new starts | 62 out of 73 (85%) |

The 96% in A Coruña is slightly optimistic: 6 of those starts were used to tune version 5.

### Quality of the map

In A Coruña, the coastline taken from OpenStreetMap is 4 m from the IGN coastline (median), and 75% of it is within 11 m. In Santander, the median gap is 11 m, but a quarter of the coastline is more than 89 m off: large sandbanks, dry in the simulated world, are water in OpenStreetMap.

## 4. The Santander test

Version 5 was frozen, then run in Santander without any adjustment. Result, with the first map: **65% instead of 96%.**

**The main cause: low shores.** 18 of the 25 failures were near shores with less than 3 m of relief. The cameras cannot make out these shores and measure the hills behind them. The boat then believes the coast is farther away than it is, and looks for its position elsewhere.

**The fix:** a measurement *farther* than the map may simply mean "shore too low to be seen", whereas a *closer* measurement is a real disagreement. The program therefore penalises the former less. Nothing in this rule is specific to Santander. On the same starts, the number of position switches on the way went from 51, 29 of them wrong, to 3, 1 of them wrong.

## 5. What we learned

1. **A full turn is essential at the start.** A single 60° view is not enough, and several turns taken while moving forward settle almost every hesitation between two similar places.
2. **A wrong starting position causes the worst failures.** With version 3, all 4 groundings and the arrival 5.8 km from the goal came from there. Hence the double check before setting off.
3. **Changing your mind too fast is as dangerous as being wrong.** In version 4, boats that knew where they were suddenly believed they were elsewhere. Tracking several positions in parallel proved safer than choosing at once.
4. **A confidence score is not enough.** Among the 389 most confident position fixes, 10 were badly wrong.
5. **The sea is both a source of information and a trap.** It makes it possible to correct the camera alignment, but distant waves were at first mistaken for the coast.
6. **"I don't know" must stay distinct from "there is nothing".** Confusing the edge of the map with the open sea, or an invisible shore with a distant one, caused a large share of the errors.
7. **A single place proves nothing.** The 96% in A Coruña hid a weakness that Santander revealed at once.

## 6. Limits

These points are missing from the simulation and may change the results:

- **The boat's movements.** The sea is flat and the cameras stay perfectly level. This is probably the biggest difference from a real inflatable boat.
- **Full turns.** The boat makes 12 per trip in A Coruña and 15 or 16 in Santander (medians), more than 2 per kilometre. The simulation takes their six views at the same instant, without counting the time or drift of a real rotation.
- **The motion between two observations.** It is computed with added errors (3% on distance, 0.45° on heading at each step), not measured in the images.
- **The tide.** The map shows a single coastline, whereas the bay of Santander uncovers large sand and mud banks, not all of which are marked in OpenStreetMap.
- **Light and weather.** No haze, backlight, rain or spray.
- **Other boats.**
- **The scenery.** The relief is real, but the height of trees and buildings is approximate.
- **Depth.** The boat avoids land and some low rocks, but knows nothing about shallows.

This prototype must therefore not be used for navigation.

## 7. What comes next

1. **Measuring the waterline (in progress).** The lower the line where the water meets the shore sits below the horizon, the closer the shore is. This works even without relief, and directly targets the remaining failures.
2. **Adding a small inertial unit** to the simulation, along with the boat's movements. Measuring the waterline depends heavily on the tilt of the cameras.
3. **Measuring the motion in the images** instead of simulating it.
4. **Reducing the number of full turns**, a constraint for a real boat.
5. **Running A Coruña and Santander again** with images, on new starts.
6. **Going real** on a motor inflatable, on a flat sea and with a GPS on board to measure the error. The hardware remains to be studied.

---

To run the simulations again or add another bay, see [this guide](docs/running.md). Data sources and licences: [DATA.md](DATA.md).
