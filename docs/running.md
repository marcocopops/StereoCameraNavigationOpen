# Running the project and adding a bay

[Back to the README](../README.md)

## Running a simulation

You need Python 3 and a graphics card or, failing that, Mesa (rendering on the processor, much slower). Development was done on Ubuntu 24.04. Allow about 2.4 GB of memory per process in Santander.

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
sudo apt install libegl1 libegl-dev      # if "libEGL.so not loaded" shows up

cd zones/santander                       # or zones/coruna
../../venv/bin/python ../../code/batch.py nav7 300 1 test
```

The arguments are the version (`nav7`), the computing time in seconds, the random seed and the name of the result. The program is run **from the folder of a zone**, because that is where it reads the map and the world. Each finished trip prints one line, and everything is saved in `test_1.json`.

Useful settings, to put in front of the command:

| Variable | Effect |
|---|---|
| `SYNTH=1` | Replaces the images with computed distances that include errors. Faster without a graphics card, but easier for the boat. |
| `MIN_HEIGHT=3` | With `SYNTH=1`, makes shores lower than 3 m invisible. |
| `CFAR=9` | Removes the low-shore fix. |
| `TILT=0.1` | Changes the random tilt of the images, in degrees (0.05 by default; versions 6 and 7). |
| `MAX_SPREAD=60`, `MAX_WAIT=30` | Version 7: a full turn is triggered when the cloud of positions exceeds this size in metres, or after this number of 60 m steps. |
| `__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json` | Forces the use of an NVIDIA card. |

To summarise a series: `../../venv/bin/python ../../code/summary.py test`.

## Contents of the repository

| Folder | Contents |
|---|---|
| `code/` | Simulation and algorithm (details below) |
| `zones/` | For each bay: GPS frame (`geo.json`), OpenStreetMap extract (`coast_osm.geojson`), boat's map (`water.png`), real coast (`water_dem.png`) and 3D world (`world/`) |
| `results/` | Raw results of all the trips with the OpenStreetMap map |
| `tools/` | Building the map and the simulated world, README figures |
| `docs/media/` | Illustrations (`es/`: Spanish versions) |

| File | Role |
|---|---|
| `render.py` | Draws what the cameras see |
| `vision.py`, `vision3.py` | Measure the distances in the image pairs |
| `waterline.py`, `sea.py` | Find the waterline, and use the nearby sea to compensate for the tilt |
| `loc_fusion.py`, `fuse2.py` | Search for the position over the whole bay |
| `nav.py` | Boat physics, route computation, first 2D navigation |
| `nav3.py` to `nav7.py` | Full trip, successive versions: `nav6.py` adds the waterline, `nav7.py` reduces the number of full turns |
| `nav6_synth.py` | Fast test of `nav7.py` without images (`SYNTH=1`) |
| `batch.py`, `summary.py` | Run and summarise series |

`nav7.py` is the version to use. It builds on the earlier files, which must therefore be kept.

The figures in `tools/figures/` are drawn in English, or in Spanish with `LANG_ES=1`.

## Adding another bay

1. **Choose the frame.** Create `zones/my_bay/geo.json` modelled on the other two. `X0` and `Y0` are the north-west corner in Web Mercator coordinates (EPSG:3857), `merc_per_px` the size of a pixel in that system, and `m_per_px` its real size: `merc_per_px` × cosine of the latitude, about 3.7 m here. `size` is the width and height in pixels, `water` a point at sea, given as [row, column].
2. **Build the boat's map**, from that folder. This step works anywhere in the world:
   ```bash
   ../../venv/bin/pip install pyarrow requests shapely
   ../../venv/bin/python ../../tools/osm_map.py --download
   ```
   If Overture Maps has removed the release given at the top of the program, replace it with a more recent one.
3. **Build the simulated world** with `../../tools/ign_world.py`, from the same folder. Its data only covers Spain: elsewhere, another source of terrain and photos is needed.

Then check the map by eye, especially where the tide goes out: a mudflat missing from OpenStreetMap becomes water for the boat.

The downloaded data keeps its own licence: see [DATA.md](../DATA.md).
