# Raw results

`coruna_*.json` and `santander_*.json`: the 25 trips made with the OpenStreetMap map, with images. The number is the random seed, the one to give to `batch.py` to get the same starts again.

Each trip contains, among others, `res` (how the trip ended), `final_dist` (true distance to the goal, in metres), `start`, `goal` and `end` (positions in map pixels), `err` (position error at each step, in metres), `log` (true positions), `n_full_turns` (full turns) and `ev` (fix at the start, rival positions, position switches).

A trip is successful if `res` is `arrived` and `final_dist` is below 100. To summarise a series: `python code/summary.py results/santander`.
