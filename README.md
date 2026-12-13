# Group 8 · Azores Express · PNSO 2026 (IST)

Ship design project for *Ship and Ocean Systems Design* 2026/27, Instituto Superior Técnico.
Group 8 (students 121529, 121534, 97439). Baseline A: gearless dual-fuel LNG/HFO container ship,
1,300 TEU at 10 t/TEU, 18–19 kn, weekly round voyage Lisbon – Ponta Delgada – Praia da Vitória – Lisbon.

The written work (tagged values, sources, decisions, AI use log) is in the group's project doc.
This repository holds the **code and data** that reproduce the numbers in it.

## Hand-in, 13 December 2026: read this first

The report (`Group8_Report.pdf`) quotes one ship of record, x = (s_H 0.50, add_row 0, add_tier 1, n_bunker 1,
LCB −2 % L), stored as `inputs.D6_IS_X`: L 180.8 × B 27.08 × D 14.79 m, T 6.93 m, 1,401 TEU, MCR 9,690 kW,
RFR 515 €/TEU.

| To reproduce | Run | Time | Result |
|---|---|---|---|
| D1–D8, D10 (every number of the report outside D9) | `cd program && python report.py` | 10–16 min | `baseline_A.json` (copy `group8_ship.json`), `results/` CSVs and figures. Checked on 13 Dec in a clean copy: identical to the committed `baseline_A.json` except its date. Printouts of the runs: `outputs/program/` |
| D9.1 SP02 | `cd program/specializations && python run_sp02.py` (course SP02 package v1.0, our design in `my_design.py`; see `README_SP02.txt`) | about 1 min (first run: a few minutes more to set up its environment) | `results/SP02_*` |
| D9.2 SP07 | Erica's package `sp07/G8_SP07_Erica/` (course SP07 Ship Plug v1.1 and Loading Computer; see its `README.txt`). Her ship is `ship/my_ship.json`: load it in the Loading Computer to repeat each condition | about 2 min per Ship Plug run | `program_results/`, `loading_computer/` (the six conditions and experiments 1–3 quoted in D9.2). Note: her run used the course program with change 19 only (light ship 8,397 t, as D9.2 states); running the Ship Plug in this `program/` (all changes, 8,568 t) gives slightly different ballast |
| D6.2 flowcharts | `cd d6 && python d6_flowchart.py` (needs Graphviz) | seconds | `d6_chart1_optimizer`, `d6_chart2_design` (.dot, .pdf, .svg, .png) |
| D8 drawings and 3D model | `cd d8 && python d8_ship.py`, then `d8_ga.py`, `d8_3d.py`, `d8_lines.py` (see `d8/README.md`) | minutes | DWG-D8.1 (2 A3 sheets), lines plan, `3d/azores_express.glb` |
| D5 | `cd d5 && python d5_validation.py` | seconds | `d5_output.txt` |

Four things to know:

1. **`checks/check_baseline.py` prints FAIL on this program, as it should.** It compares the program with the
   course's own reference run, so it can only pass on the unmodified course files; that PASS is recorded in
   `outputs/check_course_v5.1.txt`. Our changes 1–23 (`program/GROUP8_CHANGES.txt`) move the numbers.
2. **`main.py` runs the course's demonstration case** (the defaults of `inputs.py`: s_H 0.45, add_row 1, LCB −1 %,
   9,636 kW), not our ship. `report.py` designs the ship of record `D6_IS_X`.
3. **`baseline_A.json` is our ship.** Since change 20 `report.py` writes our ship of record into it (copy in
   `group8_ship.json`); the lecturer's frozen file is at tag `course-v5.1`.
4. **D9.2 SP07 in the report is Erica's course-tool study** (`sp07/G8_SP07_Erica/`). Our own SP07 code
   (`sp07/sp07_stability.py`) is an earlier cross-check and is no longer quoted in the report; its tank plan
   `sp07/DWG-SP07.1_Tank_Plan.pdf` is not the hand-in drawing (Erica's is, in `sp07/G8_SP07_Erica/drawing/`).

Other folders added after the table below: `d6/` (STU-D6.2 flowcharts), `d8/` (DWG-D8.1, lines plan, 3D model),
`report/` (the report `.docx`, the datasheet, the two standalone D9 notes and the scripts that built them),
`program/specializations/` (course SP02 package and SP07 Ship Plug, run on our ship).

## Folders

| Folder | Deliverable | Contents |
|---|---|---|
| `program/` | **Backbone** (D3, D4, D6, D7, D10 report) | Course program Stages 1–4 v5.1, imported unmodified, then our changes as commits |
| `d1/` | D1 Design Basis | `d1_route_distances.py`: great-circle and waypoint route distances (1,703.3 / 1,710.7 nm per round voyage) |
| `d2/` | D2 Reference Ships | `d2_reference_ships.csv` (12 ships), `d2_regressions.py` (fits and 95 % prediction intervals, Papanikolaou App. A.3), `d2_regressions.png`. Run from inside `d2/` |
| `d3/` | D3 Rev 6; from now on the independent D5 cross-check | `d3_model.py` and the two course files it needs |
| `d3/d3_3_power_chady/` | D3.3 power and propulsion (Chady) | Holtrop-Mennen, B-series propeller, X62DF engine choice, bow thruster, PTI, on the Rev 6 basis (18.5 kn); Word report. Base for SP02 |
| `d3/d3_4_capacities_erica/` | D3.4 hold capacity (Erica) | Course-style Stages 1-3 (bays/rows/tiers, hold count, displacement) on the pre-Rev 6 basis (DWT 17,300 t, LNG hold); `hull_model.py` is a stand-in hull (Demo 8 file not included). History and D5 |
| `d5/` | D5 Validation Note | `d5_validation.py` (a few seconds): our ship against the D2 ships on a TEU basis, error per quantity, price sensitivity, k_U calibration; `D5_validation_note.md` (the note), `d5_output.txt`, CSVs, `d5_validation.png` |
| `sp02/` | SP02 Propulsion Matching | `sp02_propulsion.py` (B-series, WinGD X62DF-S2.0 layout field, light-running margin, PTO/PTI) on the D6 ship; printout, CSV, figures. About 19 min |
| `sp07/` | SP07 Preliminary Stability Calculation | `sp07_stability.py` runs all of it (about 2 min): hull calculations and their checks, consumables and tanks with the tank and capacity plan, loading conditions and ballast plan, still-water SF/BM, GZ and IS Code 2008, BWM D-2. Printout `sp07_output.txt`, CSVs, figures |
| `outputs/` | all | printouts of the runs quoted in the project doc |

Later deliverables get their own folder (`d1/`, `d2/`, `d4/`, `d6/`, …).

## Run the backbone (`program/`)

Needs Python 3.8+, `pip install numpy matplotlib python-docx`.

```
cd program
python checks/check_baseline.py   # about 40 s; PASS only on the unmodified course files (FAIL here: see Hand-in, 1)
python main.py                    # about 35 s; the course demonstration case (see Hand-in, 2)
python report.py                  # 10-16 min; results/ CSVs, figures, draft report .docx
```

## Run the specializations

Both build the ship with the course program (they set their path to `../program`) and change none of its files.

```
cd d5 && python d5_validation.py       # a few seconds; D5 validation note numbers
cd sp02 && python sp02_propulsion.py   # about 19 min
cd sp07 && python sp07_stability.py    # about 2 min; every SP07 module, writes sp07_output.txt
```

`program/` started as the course files, copied unchanged from github.com/L-u-i-s-B-a-t-i-s-t-a/PNSO-2026,
commit f57b107, `groups/common/stages1to4_v5.1/` (check PASS recorded in `outputs/check_course_v5.1.txt`;
tag `course-v5.1`). Every change we make is a separate commit naming its scope-sheet ID, so
`git diff course-v5.1 -- program/` shows exactly what Group 8 changed. `baseline_A.json` was the lecturer's
frozen Baseline A until change 20; since then `report.py` writes our ship into it (see Hand-in, 3).

## Run the D3 model (Rev 6, cross-check)

Needs Python 3.8+ and numpy.

```
cd d3
python d3_model.py
```

It takes about 20 s and prints Round 1 (Rev 0 → Rev 1), the revisions table, the Rev 6 report, the
response-to-inputs table and the beam-or-ballast comparison. The output must match
`outputs/design_output_rev6.txt` exactly:

```
cd d3
python d3_model.py > ../outputs/check.txt
diff ../outputs/check.txt ../outputs/design_output_rev6.txt && echo "Rev 6 reproduced"
```

**In Colab** (private repo): create a GitHub personal access token with read access to this repo, store it in
Colab's Secrets panel as `GH_TOKEN`, then

```
from google.colab import userdata
token = userdata.get("GH_TOKEN")
!git clone https://{token}@github.com/fabricioxpro/group8-azores-express.git
%cd group8-azores-express/d3
!python d3_model.py
```

Never paste the token into a notebook cell or commit it.

## Pinned course files

`d3_model.py` imports `make_hull.py` from its own folder, and `make_hull.py` reads `KCS_offsets.csv` from the same
folder (if the CSV is missing it downloads it, so keep it here to run offline). Both are copied unchanged from the
course repository github.com/L-u-i-s-B-a-t-i-s-t-a/PNSO-2026, commit f57b107 (5 Dec 2026),
`groups/common/stages1to4_v5.1/`.

| File | md5 | Note |
|---|---|---|
| `d3/make_hull.py` | 4bf4905858bc9bece78f9b3cd0f4e1f8 | v5.1; the v5.0 file (`stages1to4/`, `week3/`) gives identical output |
| `d3/KCS_offsets.csv` | c9b940f4d9600aa0af4783269b43f39f | same in every course folder |
| `d3/d3_model.py` | cbc3628b2444cd8d884428a51d7aaf45 | Rev 6 (tag `rev6`) |

Do not update the course files silently: if a new course release changes them, rerun, compare with the stored
output, and record any change in the project doc.

## Revisions

Each design revision that the report quotes is a git tag. `git checkout rev6` gives exactly the code behind the
Rev 6 numbers.

| Tag | Date | What |
|---|---|---|
| `rev6` (commit `4659c0a`) | 6 Dec 2026 | D3 converged: B 28.8 m, course Stage 4 stability; Δ 22,380 t, 1,434 TEU, MCR 12.19 MW |
| `course-v5.1` (commit `0e7cfbe`) | 6 Dec 2026 | Course program v5.1 imported unmodified into `program/`; check PASS |

Tags are created on GitHub (Releases → Draft a new release → new tag on the listed commit). If a tag is missing,
`git checkout <commit>` with the hash in the table does the same.

## AI use

Code in this repository was written with the help of Claude (Anthropic); this is declared in the AI use log of
the project doc, as the course requires.
