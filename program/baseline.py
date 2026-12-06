"""baseline.py : the only door of a specialization to Baseline A

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    from baseline import load, variant
    A = load()                                  # the frozen numbers of baseline_A.json, checked against their SHA-256
    A["datasheet"], A["ship"]["L"], A["economics"]["fin"]["RFR"] ...    read only: a change raises TypeError
    v = variant({"N_REEFERS": 300}, "SP03")     # Baseline A closed again with some inputs changed: variant_SP03.json

    python baseline.py                          checks baseline_A.json and prints its datasheet

How independence is kept: report.py writes baseline_A.json once, after D6, with a
checksum; every specialization reads it through load(), and cannot change it. A specialization that needs a changed
Baseline (a new generator, another hull) calls variant(overrides, label): the design variables x of Baseline A and the
inputs of inputs.py named in overrides are changed for that run only, the ship is closed and judged again, and the
datasheet is printed in three columns: Baseline A, the variant, the difference. The Baseline numbers never change.
"""
import json
import os
from types import MappingProxyType

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(HERE, "baseline_A.json")
X_KEYS = ("s_H", "add_row", "add_tier", "n_bunker", "LCB")       # the design variables of D6


def _frozen(v):
    """A read-only view: dictionaries as MappingProxyType, lists as tuples, all the way down."""
    if isinstance(v, dict):
        return MappingProxyType({k: _frozen(w) for k, w in v.items()})
    if isinstance(v, list):
        return tuple(_frozen(w) for w in v)
    return v


def load(path=JSON_FILE):
    """baseline_A.json, checked: the SHA-256 of its content must be the one written by report.py."""
    from report import checksum
    if not os.path.exists(path):                       # say what to do
        raise FileNotFoundError(f"{os.path.basename(path)} is not there yet: run python report.py first (about 16 min)")
    with open(path) as f:
        data = json.load(f)
    if checksum(data["content"]) != data["sha256"]:
        raise ValueError(f"{os.path.basename(path)} has been changed since report.py wrote it (SHA-256 differs): "
                         "run python report.py again, do not edit the file")
    return _frozen(data["content"])


def variant(overrides, label, path=JSON_FILE):
    """Baseline A closed again with overrides = {name: value}: names in X_KEYS change the design variables, any other
    name an input of inputs.py (for this run only). Prints Baseline A, the variant and the difference for every line of
    the datasheet, and writes variant_<label>.json. Returns (r, ev, rows)."""
    import inputs as I
    import main
    from report import checksum, datasheet, plain
    A = load(path)
    x = dict(A["x"])
    x.update({k: v for k, v in overrides.items() if k in X_KEYS})
    saved = {k: getattr(I, k) for k in overrides if k not in X_KEYS}
    try:
        for k, v in overrides.items():
            if k not in X_KEYS:
                if not hasattr(I, k):
                    raise KeyError(f"{k} is neither a design variable {X_KEYS} nor an input of inputs.py")
                setattr(I, k, v)
        I.operating_speed()                                # a port input may move the operating speed
        r = main.design(x)
        if r is None or r["status"] == "REJECTED":
            raise ValueError(f"the variant {label} does not close or is rejected by Stage 4 ({r and r['status']})")
        ev = main.evaluate(r)
        new = datasheet(r, ev, {"x": x})
    finally:
        for k, v in saved.items():
            setattr(I, k, v)
        I.operating_speed()
    rows = []
    print(f"VARIANT {label}: {overrides}")
    print(f"  {'quantity':<42} {'Baseline A':>16} {'variant':>16} {'difference':>12}")
    for (name, a, unit), (_, b, _) in zip(A["datasheet"], new):
        b = plain(b)
        d = b - a if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) else ""
        rows.append((name, a, b, d, unit))
        fa = f"{a:16,.3f}" if isinstance(a, float) else f"{str(a):>16}"
        fb = f"{b:16,.3f}" if isinstance(b, float) else f"{str(b):>16}"
        print(f"  {name[:42]:<42} {fa} {fb} {d if d == '' else f'{d:+12,.3f}':>12} {unit}")
    content = plain(dict(label=label, overrides=overrides, x=x, baseline_sha256=checksum(dict(A_content(path))),
                         datasheet=rows))
    with open(os.path.join(HERE, f"variant_{label}.json"), "w") as f:
        json.dump(dict(sha256=checksum(content), content=content), f, indent=1, sort_keys=True)
    return r, ev, rows


def A_content(path=JSON_FILE):
    """The content of baseline_A.json as plain dictionaries (for the checksum of the variant's parent)."""
    with open(path) as f:
        return json.load(f)["content"]


if __name__ == "__main__":
    A = load()
    print(f"baseline_A.json: version {A['version']} of {A['date']}, SHA-256 checked; x = {dict(A['x'])}")
    for name, value, unit in A["datasheet"]:
        print(f"  {name:<42} {value:>16,.3f} {unit}" if isinstance(value, float)
              else f"  {name:<42} {value!s:>16} {unit}")
