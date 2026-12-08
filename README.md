# Group 8 · Azores Express · PNSO 2026 (IST)

Ship design project for *Ship and Ocean Systems Design* 2026/27, Instituto Superior Técnico.
Group 8 (students 121529, 121534, 97439). Baseline A: gearless dual-fuel LNG/HFO container ship,
1,300 TEU at 10 t/TEU, 18–19 kn, weekly round voyage Lisbon – Ponta Delgada – Praia da Vitória – Lisbon.

The written work (tagged values, sources, decisions, AI use log) is in the group's project doc.
This repository holds the **code and data** that reproduce the numbers in it.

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
python checks/check_baseline.py   # about 40 s; PASS = course Baseline A reproduced
python main.py                    # about 35 s; the design run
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
`git diff course-v5.1 -- program/` shows exactly what Group 8 changed. `baseline_A.json` is the lecturer's
frozen Baseline A and is never edited.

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
