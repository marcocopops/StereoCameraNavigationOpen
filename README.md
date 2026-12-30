# Coastal navigation without GPS

**English** · [Español](README.es.md)

**A simulated boat, dropped anywhere in a bay, finds its position with two cameras and an OpenStreetMap map, then makes its own way to the requested point.**

![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-stereo_vision-5C3EE8?logo=opencv&logoColor=white)
![NumPy and Numba](https://img.shields.io/badge/NumPy_+_Numba-computation-013243?logo=numpy&logoColor=white)
![ModernGL](https://img.shields.io/badge/ModernGL-3D_world-444444)
![No neural network](https://img.shields.io/badge/neural_network-none-00897b)

![A full trip: the boat looks for its position, finds it, then heads for the goal and stops 55 m away](docs/media/trip.gif)

<sub>Simulated trip in A Coruña, sped up. Top left, what one camera sees. On the right, the boat's map. **Each blue circle is a place where the boat had to turn full circle to find its position or check it: 8 times on this trip, against 14 with the previous version.** The true position (in green) is only there for checking: the boat does not know it.</sub>

- **119 successful trips out of 131** (91%) with the OpenStreetMap map: 74 out of 77 in A Coruña, 45 out of 54 in Santander. [All the trips, and the earlier ones](#the-real-test-a-bay-never-seen-before)
- **No GPS, no compass.** On arrival, the boat is typically about 36 m from the goal in A Coruña and 46 m in Santander.
- **The price to pay:** the boat still has to stop and look all around, 9 times per trip in A Coruña and 11 times in Santander (medians). It used to be 12 and 15 or 16. [When and why](#the-weak-point-turning-full-circle)
- Everything is simulated, on a flat sea. [What is not proven yet](#what-is-not-proven-yet)

## How it works

| 1. See | 2. Find the position | 3. Navigate |
|---|---|---|
| ![The measured distances draw the coast around the boat](docs/media/see.gif) | ![The possible positions shrink to a single point](docs/media/search.gif) | ![The measured distances fall into place on the map during the trip](docs/media/navigate.gif) |
| The two cameras measure the distance to the coast in every direction. | The boat looks for the place on the map from which the coast would have that same shape. | It follows a route that avoids land and corrects its position with what it sees. |

The idea is close to what a sailor does without GPS: look at the coast, recognise it on the map, then keep checking along the way.

## Step 1: building the boat's map

![Three images: the OpenStreetMap data, the land or water map, and the places where it is wrong](docs/media/map.png)

The map comes from **OpenStreetMap**, an open database that covers the whole world. The program keeps the sea and the rivers, then removes everything the boat must avoid: rocks, islets, beaches and mudflats. Only two values are left, land or water.

In A Coruña, the resulting coastline is typically **4 m** away from the official one. In Santander, shown above, the tide uncovers large sandbanks that OpenStreetMap does not always mark, so the boat can run aground there.

This is the only map the boat has.

## Step 2: measuring distances with two cameras

The two cameras are 2 m apart, so the same point does not appear at the same place in both images: **the closer it is, the more it shifts.** That shift gives the distance.

![A nearby rock shifts by 24.5 pixels and is 272 m away. The Tower of Hercules shifts by 8 pixels and is 832 m away](docs/media/stereo.png)

Doing this for every pixel rebuilds the coast in 3D from just the two images:

![Point cloud of the coast, computed from the two images, seen from several angles](docs/media/point_cloud.gif)

<sub>About 550,000 points, in their original colours. This full cloud is only for illustration: to navigate, the boat keeps a single distance per degree, which is enough and faster.</sub>

The points stretch out with distance, and that is the real limit of the method: the typical error is 19 m at 500 m, but 75 m at 1 km and 300 m at 2 km.

The boat therefore uses a second clue, the **waterline**: the lower the edge of the water sits below the horizon in the image, the closer the shore. This works even when the shore is too flat to stand out in 3D.

<details>
<summary>What if the cameras are slightly misaligned?</summary>

A misalignment of 0.05° is enough to throw off a distance by 110 m at 500 m. The boat notices it thanks to the sea: it knows the height of its cameras, and therefore the distance of each row of water in the image. If stereo gives something else, the difference reveals the misalignment, and the boat corrects it continuously.

</details>

## Step 3: looking all around

At the start, the boat turns full circle and takes six pairs of images, one every 60°. Each blue point is a measured distance. Together, they draw the shape of the bay around it.

![The six views side by side, and the measured distances appearing one by one around the boat](docs/media/full_turn.gif)

## Step 4: finding that shape on the map

The program tries **every place in the bay, in 180 possible directions**, and each time compares what the boat should see with what it measured.

![Map of the possible positions after one, two, three, then four full turns](docs/media/heatmap.gif)

A single turn is not enough: many stretches of coast look alike. So the boat moves 300 m forward and starts again. A wrong hypothesis does not last long, because it would have to explain all the turns at once.

| | Correct position, within 100 m |
|---|---|
| After 1 full turn | 59% |
| After 4 full turns | **87%** |

<sub>Over 614 trials with images in A Coruña, made with a first map (see below). The boat only sets off once two searches in a row agree.</sub>

## Step 5: navigating without getting lost

![On the left, the measured distances laid on the map. On the right, the cloud of 600 possible positions, spreading and tightening](docs/media/tracking.gif)

- **On the left:** the route is computed to go around land with a margin. Every 60 m, the boat looks ahead and compares with the map.
- **On the right:** it never assumes it knows exactly where it is. It keeps **600 possible positions**, moves them along with it, and favours those that best match the images. The cross is its estimate, the green arrow its true position.
- **If the position was wrong:** at each full turn, the boat searches the whole bay again. Another plausible position is tracked in parallel, and the boat only changes its mind if that one explains the images clearly better.

### The weak point: turning full circle

A full turn is a real constraint for an actual boat. It used to happen at fixed intervals. Now the boat only turns when it needs to:

- **at the start**, every 300 m, until two searches in a row give the same place (at least two turns);
- **on the way**, when its position becomes blurred, when another position remains plausible, or after 1.8 km without a check;
- **in front of an obstacle**, to find a way through, and **on arrival**, to confirm.

![The same trip before and after: 14 full turns, then 8](docs/media/turns.png)

| Full turns per trip (median) | Before | Now |
|---|---|---|
| A Coruña | 12 | **9** |
| Santander | 15.5 | **11** |

<sub>Before: 25 trips. Now: 131 trips, about 3.9 km long in A Coruña and 5.3 km in Santander.</sub>

The simulation is still lenient on this point: it takes the six views of a turn at the same instant, without counting the time or the motion of the manoeuvre.

### The long-term goal: no more full turns

Ideally, the boat would never turn full circle. It would sail like a real boat, keep to its route, and **turn as little as possible, only towards the areas worth looking at**: a headland, a harbour entrance, a stretch of coast that settles the doubt between two possible positions.

This is a goal, not a result. It calls for research on two points:

- **simulating the boat's motion realistically**, with the time each manoeuvre takes and the drift that comes with it;
- **choosing where to look**, by working out which direction would tell the boat the most about its position.

## The whole picture

```mermaid
flowchart LR
  I["<b>Two 4K images</b>"] --> S["<b>Distances</b><br/>one per degree<br/>OpenCV, Numba"]
  G["<b>OpenStreetMap</b>"] --> C["<b>Map</b><br/>land or water<br/>OpenCV"]
  S --> R["<b>Position search</b><br/>the whole bay<br/>Numba, SciPy"]
  C --> R
  R --> F["<b>Tracking</b><br/>600 possible positions<br/>particle filter"]
  S --> F
  F --> A["<b>Route</b><br/>avoids land<br/>A*"]
  A --> N["<b>Move 60 m</b><br/>and start again"]
```

## The simulated world

![Aerial view of the simulated bay of A Coruña](docs/media/world.jpg)

<sub>Derivative work of PNOA and MDT, CC-BY 4.0 scne.es</sub>

The 3D bay is built from the **terrain data and aerial photos of the IGN**, Spain's national geographic institute. The images are deliberately imperfect: noise, different brightness between the cameras, slightly misaligned cameras, and a small random tilt (0.05°) in every image. A current also pushes the boat.

The boat **never has access to this world**, only to the images and the OpenStreetMap map. Otherwise the test would be worthless.

## The real test: a bay never seen before

The algorithm was tuned in A Coruña, then frozen and run in Santander without any adjustment. The success rate fell from 96% to **65%**.

The main cause: around Santander, many shores are very low.

![The cameras look over a flat shore and measure the distance to the relief behind it](docs/media/low_shores.png)

The boat therefore believed the coast was farther away than it is. The fix comes down to one idea: **measuring farther than expected becomes a minor error**, because the shore may simply be invisible, while measuring closer is still a real contradiction. With it, the success rate rose to **85%** on new starting points. The boat has since learned to look for the waterline as well.

Those trials used a first map, taken from screenshots, which is not in this repository. Here are the trips made with the current version and the OpenStreetMap map:

![All the trips made with the OpenStreetMap map, in A Coruña and Santander](docs/media/trips.png)

| Successful trips | First map, earlier version | OpenStreetMap map, current version |
|---|---|---|
| A Coruña | 137 out of 142 (96%) | 74 out of 77 (96%) |
| Santander | 62 out of 73 (85%) | 45 out of 54 (83%) |

<sub>A trip is successful if the boat announces its arrival less than 100 m from the goal. Starts and goals are drawn at random. The two columns do not only differ by the map: the current version turns less, and its images are slightly tilted, which makes the task harder.</sub>

**12 trips out of 131 failed.** In 7 of them, the boat did reach the area of the goal, but stopped between 100 and 250 m from it. In 2 others, in Santander, it ran aground. Santander remains the harder bay, and the next step is to arrive more precisely.

## The technologies

| Need | Technique | Tool |
|---|---|---|
| Build the map | OpenStreetMap areas, read from Overture Maps | PyArrow, Shapely, OpenCV |
| Measure distances | Stereo vision by image correlation, waterline detected by colour | OpenCV, Numba |
| Find the position | Search over the whole bay, then refinement (Nelder-Mead) | Numba, SciPy |
| Track the position | Particle filter | NumPy, Numba |
| Choose the route | A* | Python |
| Simulate the cameras | Off-screen 3D rendering | ModernGL (OpenGL, EGL) |
| Build the world | IGN terrain data and aerial photos | Rasterio |

There is **no neural network**: every decision the boat makes can be replayed and explained. That is what made it possible to understand the Santander failure.

## What is not proven yet

- **Nothing has been tested on the water.** The simulated sea is flat: no swell and no tide, and the boat barely tilts. This prototype must not be used for navigation.
- **Full turns are free in the simulation.** On the water, each one would take time and add errors, because the boat drifts while turning.
- **The boat's motion is assumed to be known**, with realistic errors. It is not measured in the images yet.
- **The waterline is too easy to see here.** The simulated water has clean colours. Foam, reflections or wet sand would make it harder to find.
- **The map has only been checked in Spain.** Elsewhere, OpenStreetMap may be less accurate, or miss more sandbanks.

## Going further

- [The full report](REPORT.md): method, measurements, mistakes and next steps.
- [Run the project or add a bay](docs/running.md).
- [The raw results](results/README.md) of the trips.
- [The data and its licences](DATA.md).

<sub>Code: [Apache-2.0](LICENSE). Map: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Terrain and aerial photos: derivative work of PNOA and MDT, CC-BY 4.0 [scne.es](https://www.scne.es).</sub>
