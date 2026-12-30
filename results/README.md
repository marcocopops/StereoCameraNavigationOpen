# Raw results

Trips made with the OpenStreetMap map, with images:

- `nav7/`: the 131 trips of the current version;
- `nav5/`: the 25 trips of the previous version, which turned full circle more often.

The trip shown in the README animation (A Coruña, seed 601, trip 2) was recorded separately, with the images rendered on another machine. It differs slightly from the one in `nav7/`.

`coruna_*.json` and `santander_*.json` are the two bays. The number is the random seed, the one to give to `batch.py` to get the same starts again.

Each trip contains, among others, `res` (how the trip ended), `final_dist` (true distance to the goal, in metres), `start`, `goal` and `end` (positions in map pixels), `err` (position error at each step, in metres), `log` (true positions), `n_full_turns` (full turns), `cause` (reasons for these turns, version 7) and `ev` (fix at the start, rival positions, position switches).

A trip is successful if `res` is `arrived` and `final_dist` is below 100. To summarise a series: `python code/summary.py results/nav7/santander`.
