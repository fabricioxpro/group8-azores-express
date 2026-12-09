"""Shared set-up for the analysis scripts of the 8 Dec 2026 corrections: paths and the building of one ship."""
import contextlib
import io
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "sp07"))
sys.path.insert(0, os.path.join(ROOT, "program"))
os.chdir(os.path.join(ROOT, "program"))

import inputs as I                     # noqa: E402
from main import design, evaluate     # noqa: E402

OLD_X = dict(s_H=0.322, add_row=1, add_tier=0, n_bunker=2, LCB=-4.0)   # the first D6 ship (h_DB 0.8 m)
RULE_X = dict(s_H=0.344, add_row=1, add_tier=0, n_bunker=2, LCB=-4.0)  # course rule with h_DB = B/20
NEW_X = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)     # B/20 + IS Code check (decision i)


def set_double_bottom(solas):
    """solas True: h_DB = B/20 (set in Stage 1), False: the course value 0.8 m."""
    I.H_DB_SOLAS = solas
    I.h_DB = 0.8


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def parse_x(text):
    """'0.5,0,1,1,-2' -> design vector dict"""
    v = [float(s) for s in text.split(",")]
    return dict(s_H=v[0], add_row=int(v[1]), add_tier=int(v[2]), n_bunker=int(v[3]), LCB=v[4])


def build_conditions(ship, hull):
    """SP07 tanks and conditions of a closed ship: (H, tk, rows, conds, T_max)."""
    import sp07_tanks as TK, sp07_conditions as C
    from sp07_hull import Hull
    from freeboard import freeboard
    H = Hull(hull)
    rows, _ = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"], "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    T_max = freeboard(ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"], hull["h"]["CWP"])["T_max"]
    return H, tk, rows, T_max
