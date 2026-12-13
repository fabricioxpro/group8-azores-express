"""my_ship.py : WHICH SHIP the SP07 Ship Plug puts into the Loading Computer

Leave MY_X = None and you get the ship of YOUR program folder (the one in your baseline file, as your inputs.py
closes it). To float a different candidate of YOUR design, replace None by its design variables, for example:

MY_X = {
    "s_H": 0.34,        # share of the containers carried in the holds
    "add_row": 1,       # rows added to the standard hold
    "add_tier": 0,      # tiers added on deck
    "n_bunker": 2,      # bunkering stops (Baseline A)   <- the keys are the ones of your baseline file
    "LCB": -3.0,        # % L, the longitudinal centre of buoyancy
}

Copy the keys from your baseline file (baseline_A.json or baseline_B.json, entry "x") and change the values.
Save this file and run again. The program closes the ship; if it rejects it, the window says so: change a value.
"""
MY_X = {"s_H": 0.5, "add_row": 0, "add_tier": 1, "n_bunker": 1, "LCB": -2.0}   # Group 8 ship of record (D6_IS_X, change 19)
