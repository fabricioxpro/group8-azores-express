SP07 SHIP PLUG: YOUR OWN SHIP IN THE LOADING COMPUTER
Ship and Ocean Systems Design 2026

WHAT IT IS
The SP07 Loading Computer on your group page floats a ship and checks it. Until now it showed one ship (Baseline A as we
released it). With this package it floats YOURS: the ship your own program closes. It takes four steps, about 5 minutes
(plus a few minutes the first time, to prepare itself).

QUICK START (4 steps)
   1. Unzip this file and copy its folder "specializations" INTO your program folder (the one with main.py and
      inputs.py), beside them. If a "specializations" folder is already there (SP01 or others), say yes to merging.
   2. (Only if you want another candidate than your baseline) open specializations/my_ship.py with Notepad or TextEdit
      and give your design variables. Leave it as it is to use your program's ship.
   3. Windows: double-click specializations/RUN_SHIP_PLUG_Windows.bat.
      Mac: open specializations/run_ship_plug.py with IDLE and press F5.
      Wait for "Done. Your ship is in ... my_ship.json" (about 2 minutes).
   4. Open the SP07 Loading Computer on your group page, press "Load my ship" and choose my_ship.json.
      A line at the top says which ship you are working on. "Back to this page's ship" returns to ours.
   Any Python 3.10 to 3.14 works, Anaconda included.

THE REPORT (new in v1.1)
To get your SP07 report for the same ship: Windows, double-click specializations/RUN_SP07_REPORT_Windows.bat; Mac, open
specializations/run_sp07_report.py with IDLE and press F5. About 2 minutes. It writes, in specializations/results, the
SP07 tables, the figures, your Word draft D9_SP07_draft.docx and SP07_verdict.txt (one page: every condition, pass or
fail). Run it again after any change in inputs.py or my_ship.py.

THEN
Work as you did before: stowage, consumables, ballast, GZ curve, the remedies. Export your conditions as CSV for your
report. In the report, say which ship each result belongs to (the line at the top of the page gives its main
dimensions; keep my_ship.json with your files).

WHAT SHIP DOES IT TAKE
- Your program folder is read as it is: your inputs.py and your baseline_A.json close the ship. If you changed inputs.py
  (for example h_DB), the ship of my_ship.json is the one with your change. Run again after any change.
- Another candidate: in my_ship.py, MY_X = {...} with the design variables of the entry "x" of baseline_A.json
  (copy the keys, change the values). The program closes that ship; if it cannot, the window says so.

WHAT IT DOES NOT DO (read this)
- The ship must be one your program can close from its design variables. A hull you drew yourself in SP05 (your own
  C_B, LCB, L, B, T, D) cannot be loaded here yet. For now keep using the page's own ship for that hull.
- The Loading Computer floats the ship, it does not design it. If your ship fails a criterion, the cure is in the
  stowage, the ballast or the ship; try them on the page.
- Everything not in your program (tanks, light-ship items, the assumptions) is ours: see SP07_assumed.csv in the SP07
  results zip.

IF SOMETHING GOES WRONG
The window says what happened. Send us a screenshot of it, and the file my_ship.json if it was written.
Do not move or rename the files in specializations/.
