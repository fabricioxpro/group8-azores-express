"""export_ship.py : the ship of the program, written for the SP07 Loading Computer (my_ship.json)

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · SP07 Ship Plug

    python export_ship.py          reads my_ship.py (your design variables), closes the ship with YOUR inputs.py,
                                   builds the loading conditions as SP07 does and writes my_ship.json (about 2 min)

Then open the SP07 Loading Computer, press "Load my ship" and choose my_ship.json.
Nothing here changes your program: it only reads it.

my_ship.json holds exactly what the Loading Computer needs to float YOUR ship: the hull (offsets), the tanks, the light
ship, the container slots, the limits and the still-water strength envelopes. The Loading Computer does the rest.
"""
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FORMAT = "sp07-ship/1"


def _clean(o):
    """JSON-safe: numpy to python, non-finite to None."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.floating, float)):
        o = float(o)
        return o if np.isfinite(o) else None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


GENERIC_QS = [
    "Which condition fails first, which criterion, and by how much? Say it with the numbers of the page.",
    "Which check sets the ballast of each condition (GM, draught, trim, propeller, bow)? Press Empty all and see what then fails.",
    "Fill one ballast pair to 50 % instead of 100 %: how much GM do you lose to the free surface?",
    "Which condition governs the still-water bending moment, and with what share of the permissible value?",
    "Propose one change to the stowage or to the ship and check its direction on the page before you defend it in the report.",
]


def build(st, r, inputs, inputs_x=None):
    """The DATA object of the Loading Computer from a study (conditions.study) of the closed ship r."""
    H, S, lim = st["H"], st["S"], st["lim"]
    s, I = r["ship"], inputs
    hull = dict(x=np.round(H.x_all, 5), z=np.round(H.z, 5), Y=np.round(H.Y_all, 4), L=H.L, B=H.B, D=H.D, step=int(round(len(H.x_all) / len(H.xs))))
    tanks = []
    for t in st["tanks"]:
        zt = [float(t["z_at"](u * t["rho"] * t["cap"])) for u in np.linspace(0.001, 1.0, 41)]
        tanks.append(dict(kind=t["kind"], name=t["name"], x1=t["x1"], x2=t["x2"], z=t["z"], y=t.get("y", 0.0),
                          cap=t["cap"], rho=t["rho"], dep=t["dep"], fsm=t["fsm"], z_tab=[round(v, 4) for v in zt]))
    ls = [c for c in st["res"] if c["key"] == "LS"][0]
    light = [dict(name=i["name"], W=i["W"], z=i["z"], x1=i["x1"], x2=i["x2"], shape=i["shape"], FSM=i["FSM"],
                  kind=i["kind"]) for i in ls["items"] if i["kind"] == "light ship"]
    for _d, _i in zip(light, [i for i in ls["items"] if i["kind"] == "light ship"]):
        if _i.get("x") is not None:        # absent key = position from the hull (engine tests !== undefined)
            _d["x"] = _i["x"]
    slots = [dict(part=g[0], tier=g[1], n=g[2], z=g[3], x1=g[4], x2=g[5]) if not isinstance(g, dict) else g
             for g in S.slots]
    res = []
    for c in st["res"]:
        d = c["cdef"]
        res.append(dict(key=c["key"], name=c["name"], boxes_def=d.get("boxes", 0), t_teu=d.get("t_teu", 0.0),
                        share=d.get("share"), ballast=bool(d.get("ballast")), all_slots=bool(d.get("all_slots")),
                        ballast_tanks=list(c["ballast_tanks"]), GM_req=c["GM_req"], Delta=c["Delta"], KG=c["KG"],
                        LCG=c["LCG"], FS=c["FS"], T_A=c["eq"]["T_A"], T_F=c["eq"]["T_F"], KM=c["eq"]["KM"], GM_f=c["GM_f"],
                        fails=list(c["fails"]), KG_lim=c.get("KG_lim")))
    env = {k: (np.round(st["env"][k], 0) if k in ("M_hog", "M_sag", "Q_pos", "Q_neg") else st["env"][k])
           for k in ("M_hog", "M_sag", "Q_pos", "Q_neg", "Q_in", "MZ", "Qcap") if k in st["env"]}
    bwm = st.get("bwm") or {}
    data = dict(
        ship=dict(L=s["L"], B=s["B"], D=s["D"], C_B=s.get("C_B"), N_H=s["N_H"], N_D=s["N_D"], n_B=s["n_B"],
                  tank_D=s.get("tank_D"), tank_z=s.get("tank_z", 0.0), prop_D=s["prop"]["Dp"]),
        I=dict(h_c=I.h_c, gap=I.gap, h_CO=I.h_CO, t_cover=I.t_cover, dh_l=I.dh_l, VCG_BOX=I.VCG_BOX, GM_MIN=I.GM_MIN,
               ARRIVAL=I.ARRIVAL, t_per_TEU=I.t_per_TEU, RHO_BW=I.RHO_BW, h_DB=I.h_DB, w_DH=I.w_DH, bay=I.bay,
               n_l=I.n_l),
        lim=dict(T_max=lim.T_max, trim_max=lim.trim_max, z_prop=lim.z_prop, TF_min=lim.TF_min,
                 T_mid_marpol=lim.T_mid_marpol, trim_marpol=lim.trim_marpol),
        av=dict(st["av"]), x0=S.x0, x_end=S.x_end,
        stores=dict(crew=st["on"]["crew"], provisions=st["on"]["provisions"]),
        env=env, hull=hull, tanks=tanks, light=light, slots=slots, res=res, bwm=bwm)
    if hasattr(S, "batteries"):                      # Baseline B (battery-electric): what its Loading Computer also needs
        from stage1 import L_AP, L_ER, bay_x
        x0 = L_AP(s["L"]) + L_ER(s["L"])
        data["coam"] = [x0, bay_x(s["n_B"] - 1, s["n_B"], s["L"]) + I.bay, s["B"] / 2 - I.w_DH, I.h_CO + I.t_cover]
        data["batteries"] = [dict(i) for i in S.batteries()]
        data["cons"] = dict(kinds=["MGO", "fresh water", "lubricating oil", "sewage", "sludge"], fixed=["MGO"])
        data["wind_extra"] = "batteries"
        data["T_s"] = r.get("T_s")
    data["meta"] = dict(lede="Your own ship, loaded from my_ship.json (" + ", ".join(
        f"{k} {v}" for k, v in (inputs_x or {}).items()) + "). Set the cargo, the consumables and the ballast of a "
        "loading condition; the page floats the ship, draws its GZ curve, checks every criterion of the IMO Intact "
        "Stability Code 2008 and the still-water strength, and tells you what fails and by how much.",
        questions=GENERIC_QS)
    return _clean(data)


def identity(data, x):
    """A short identity of the ship, shown in the banner of the Loading Computer."""
    s = data["ship"]
    h = hashlib.sha256(json.dumps(data["hull"]["Y"][::50], sort_keys=True).encode()).hexdigest()[:10]
    return dict(format=FORMAT, x=x, L=s["L"], B=s["B"], D=s["D"], C_B=s["C_B"], h_DB=data["I"]["h_DB"],
                TEU=s["N_H"] + s["N_D"], hash=h, date=time.strftime("%Y-%m-%d %H:%M"))


def main(out=None):
    sys.path.insert(0, HERE)
    import common
    import conditions as C
    import inputs as I
    try:
        import my_ship
        mx = my_ship.MY_X
    except ImportError:
        mx = None
    t = time.time()
    if mx:
        import main as M
        r = M.design(dict(mx))
        if r is None or r["status"] == "REJECTED":
            raise SystemExit("my_ship.py: this ship does not close (rejected by the program): change MY_X")
        r["ev"] = M.evaluate(r)
        common._CACHE["A"] = (None, r)
        label = dict(mx)
    else:
        A, r = common.ship_A()
        label = dict(A["x"])
    print("Closing the loading conditions (about 2 minutes) ...")
    st = C.study(r, common.Assumed("SP07"))
    data = build(st, r, I, label)
    data["id"] = identity(data, label)
    out = out or os.path.join(HERE, "my_ship.json")
    with open(out, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"my_ship.json written ({os.path.getsize(out) / 1e6:.1f} MB, {time.time() - t:.0f} s): "
          f"L {data['ship']['L']:.1f} m, B {data['ship']['B']:.2f} m, {data['id']['TEU']} TEU.")
    print("Now open the SP07 Loading Computer, press 'Load my ship' and choose this file.")
    return data


if __name__ == "__main__":
    main()
