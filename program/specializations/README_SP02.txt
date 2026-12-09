SP02 PROPULSION MATCHING ON BASELINE A: HOW TO RUN IT
Ship and Ocean Systems Design 2026 · T. Santos, L. Batista

QUICK START
   1. Unzip this file and copy the files of its folder "specializations" into hold_capacity/specializations
      (make that folder if you have none), beside main.py. If Windows asks to replace files, say yes.
   2. Windows: double-click specializations/RUN_SP02_Windows.bat.  Mac: open specializations/run_sp02.py with IDLE,
      press F5. The first time it prepares itself (a few minutes, internet needed); then your report opens.
   3. Design your propeller and engine in the SP02 explorer (portal, your group page), press "Copy my design",
      paste the block into specializations/my_design.py (replacing the word None), save, and run again.
   Any Python 3.10 to 3.14 works, Anaconda included. Everything below is detail.

SP02 runs on YOUR program folder (hold_capacity, from Stages1to4_v5.1.zip, with h_DB = 1.35 as in our email of
8 December): it reads your inputs.py and your baseline_A.json, so it matches the propeller to the ship your program gives.

1. Python, once: any of 3.10, 3.11, 3.12, 3.13 or 3.14 (Anaconda too), from https://www.python.org/downloads/
   (Windows: on the first screen of the installer, tick "Add python.exe to PATH").

2. Run SP02, in the folder hold_capacity/specializations:
       Windows:   double-click RUN_SP02_Windows.bat
                  (if Windows says "protected your PC": More info, then Run anyway)
       Mac:       right-click run_sp02.py > Open With > IDLE, then press F5 (or menu Run > Run Module)
   The first run makes SP02's own environment (internet needed, once: a few minutes). It never changes the packages
   of your own Python. SP02 then runs for about a minute and opens your draft report.
   If nothing works: open a terminal in that folder and type   python run_sp02.py   (Mac: python3 run_sp02.py)

3. Your results are in hold_capacity/specializations/results/
       D9_SP02_draft.docx          the draft of your SP02 chapter, with the gaps for you to fill
       SP02_1_resistance.csv       resistance 10-21 kn (paste it into the explorer: "Use your own ship")
       SP02_*.csv                  every table (open with Excel)
       fig_SP02_*.png              the figures: resistance, optimum propeller, engine layout diagram
       SP02_assumed.csv            every input marked ASSUMED, with why

4. Your design, the loop: explorer -> Copy my design -> my_design.py -> run -> read the checks -> back to the explorer.
   With my_design.py filled, the draft describes YOUR design and sets it beside the program's optimum, with the same
   checks as the explorer. Your engine comes from a maker's project guide: in the explorer, "Add your own engine",
   with the points of its load diagram if you can read them (diesel and gas mode).

5. Other inputs (light-running margin, shaft steel, PTI efficiency ...): open specializations/my_inputs.py with a text
   editor, remove the # in front of the line you change, put your value, save, and run again.

If something goes wrong, the window says what happened: send us a screenshot of it.
Do not move or rename the files in specializations/.
