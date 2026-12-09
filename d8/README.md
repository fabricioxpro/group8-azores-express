# D8: general arrangement, lines plan and 3D model

Everything here is drawn from the program (`../program`), for the ship of record `inputs.D6_IS_X`
(s_H 0.5, add_row 0, add_tier 1, n_bunker 1, LCB -2.0, double bottom B/20). No dimension is typed by hand:
change the program, run the five scripts again, and the drawings follow.

## Run

```
pip install -r requirements_d8.txt
python d8_ship.py        # arrangement + rule checks  -> d8_layout.json, d8_checks.txt
python d8_ga.py          # GA, 2 sheets A3            -> GA_sheet1/2 .dxf .pdf .png, DWG-D8.1_General_Arrangement.pdf
python d8_3d.py          # 3D model                   -> 3d/ (glb, obj, stl, html viewer, mesh hydrostatics)
python d8_lines.py       # lines plan, A3             -> LINES_plan .dxf .pdf .png
python d8_check_dims.py  # reads the DXFs back: every dimension against the geometry, sheet size
```

## What is where (scope sheet)

| Scope item | File |
|---|---|
| DWG-D8.1 GA (A3): profile, midship section, main deck, main dimensions, bays/rows/tiers, forward superstructure with sight line, LNG aft with TCS, bunkering station and vent mast | `DWG-D8.1_General_Arrangement.pdf` (sheets 1 and 2), editable `GA_sheet1.dxf`, `GA_sheet2.dxf` |
| STU-D8.1 hydrostatics check | table on `LINES_plan.pdf`; `3d/d8_mesh_hydrostatics.json`; the program's `results/D8_hydrostatics.csv` |
| STU-D8.2 container count on own lines | `d8_checks.txt` (slots drawn = program count, 678 + 723 = 1,401 TEU); cargo configuration table on GA sheet 1 |
| STU-D8.3 3D hull form with containers in holds and on deck, cargo-hold bulkheads, collision bulkhead, deckhouse | `3d/azores_express.glb` (and .obj, .stl), `3d/azores_express_3d.html` |

## The 3D model

Hull from the program's offsets (closed solid; its hydrostatics are checked against the program). Sized from the
calculations: containers in their slots (678 + 723), inner hull w_DH = 2.10 m and tank top h_DB = 1.35 m, cell guides
at the row boundaries (down to where the inner hull is wide enough, as Stage 2 counts the rows), coamings 1.60 m and
pontoon hatch covers 0.60 m, one-tier lashing bridges in the 0.8 m gap between the 40 ft hatches, watertight
bulkheads of the GA, the LNG tank (377 m3, 16.25 x 5.44 m) with TCS, bunkering stations, vent mast and piping,
deckhouse 5 x 2.80 m on the 2.60 m forecastle with windows from the 1.0 m sill of the sight-line check, bridge
wings to B/2, funnel top at 28 m, 4-blade propeller D = 5.55 m, A_E/A_0 = 0.61, P/D 1.12, bow thruster openings.
Drawn only (no calculation behind them): rudder (NACA 0018, about L T / 60), anchor pockets, radar mast.
The viewer (`3d/azores_express_3d.html`) works offline; `3d/view_*.png` are screenshots of it.

## The DXF files

The DXF is drawn in paper millimetres (the A3 sheet is 420 x 297), so it opens at the right size in any CAD
program and prints 1:1. Each view has its own scale (profile and deck 1:500, section 1:300, details 1:250, body
plan 1:150) and its dimensions use a style with DIMLFAC = 1 / scale factor, so they show metres. Layers:
`HULL, DECK, STRUCTURE, BHD_WT, BHD_SUPPORT, HATCH, CONT_HOLD, CONT_DECK, DECKHOUSE, MACHINERY, LNG, WATERLINE,
SIGHT_LINE, CENTRELINE, DIM, TEXT`, so a part can be switched off or recoloured. The PDFs are rendered from the
DXF at the exact A3 size (scale checked: 180.80 m on the profile measures 361.6 mm).

## Arrangement choices (constants at the top of `d8_ship.py`)

* Collision bulkhead at x = 171.0 m. The program's fore peak (`L_FP_m` = 15.1 m) puts it at 165.7 m, 19 m aft of
  the reference point P, outside the SOLAS II-1/12 window (170.08 to 175.57 m). The space 165.7 to 171.0 m becomes
  a deep ballast tank with fresh water above; fore peak + deep tank hold the water of the program's "FP" tank.
* Watertight bulkheads every two 40 ft holds: holds 1 (single) to 6 from forward; the other hold ends are
  support bulkheads.
* Deckhouse 12 m long, 5 tiers of 2.8 m on the 2.6 m forecastle (inputs.py and freeboard.py). Forward of
  x = 165 m the forecastle is narrower than 18 m, so the deckhouse follows its side: 15.8 m wide aft, 6.1 m at the
  front, 132 m2 a tier. The program's tonnage block still takes 12 x 18 = 216 m2 (GT slightly high).
* Engine casing and funnel at the stern, LNG tank on the aft deck bay over the engine room (program), TCS on top
  of the tank, bunkering stations P and S beside the tank ends, vent mast on the starboard side with its outlet
  at 30.0 m (15.2 m above the deck), 11.7 m from the engine-room air intakes.
* Sight line: the officer's eye 4.0 m aft of the FP (inputs.py). The line over the wheelhouse window sill
  (1.0 m above the floor) meets the sea 109 m ahead of the bow at the design draught and 126 m in the ballast
  departure condition; the limit is 2 L = 362 m.

## Notes for the report

* The propeller (D = 5.55 m from the power prediction) leaves about 0.55 m to the hull above it at x = 3 m
  (0.10 D); with the KCS stern scaled to T = 6.93 m there is little room. Worth a line in D3.
* The 3D hull closed at the design waterline gives 21,918 t against 21,925 t of the program (-0.03 %);
  KB, BM, C_WP, LCF and TPC agree within 0.15 %.
