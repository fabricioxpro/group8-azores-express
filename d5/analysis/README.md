# Analysis scripts of the 8 Dec 2026 corrections (change 19)

These scripts produced the numbers of the corrections note and of the guide `G8_Corrections_Guide.docx`.
They run from this folder and write into `out/`. They use the program and SP07 of this repository as they are after
the patch (double bottom B/20 in `program/stage1.py`, IS Code ballast in `sp07/sp07_conditions.py`).

| Script | What it does | Time | Numbers it gives |
| --- | --- | --- | --- |
| `a1_sweep_solas.py` | the 640-candidate sweep with h_DB = B/20 (`0/2` and `1/2` in two terminals, then `--merge`) | 20 min | 104 feasible candidates, course rule ship D 11.88 m, 1,412 TEU |
| `a2_is_screen.py 9745` | IS Code 2.2 + 2.3 screening of the feasible candidates by MCR, ballast added 4 pairs at a time | 15 min | 13 ships with D 11.88 m fail with 5,300-6,000 t, first pass x = (0.5, 0, 1, 1, -2) |
| `a3_is_check_one.py 0.5,0,1,1,-2` | one ship: all SP07 conditions and the exact ballast search pair by pair (`--old` for h_DB 0.8 m) | 3 min | HOM pass with 1,200 t, LT with 1,590 t |
| `a4_compare_versions.py` | datasheets of the first D6 ship, the course rule with B/20 and the corrected ship, and their errors against the D2 fits | 1 min | tables of sections 1 and 2 of the note |
| `a5_light_ship_factor.py` | program light ship at the dimensions of 5 ships with a known light ship | 30 s | model -10.8 % on average, factor 1.12 (sensitivity only) |
| `a6_figures.py` | the 4 figures of the guide | 3 min | `out/fig_*.png` |
| `guide/build_guide.js` | builds the Word guide from the figures (`npm install docx` once, after `a6`) | 5 s | `out/G8_Corrections_Guide.docx` |

The validation itself is `../d5_validation_matched.py` (section 4 and 5 of the note), and the official choice with the
IS check is `../../sp07/sp07_d6_is.py` (about 45 min, same answer as a2). The light-ship sensitivity: set
`LS_CALIB = 1.12` in `program/inputs.py`, run a1 and a2 again, then set it back to 1.0.
