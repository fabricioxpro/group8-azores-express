"""check_baseline.py : does main.py still give the reference run of Baseline A?

Run it from the project folder or from this folder:
    python checks/check_baseline.py            compare a new run of main.py with the reference
    python checks/check_baseline.py --save     store the new run as the reference (lecturer: only after a change
                                               whose new numbers are recorded in CHANGELOG.txt)

How it compares:
    1. The whole printout, character for character. Identical: PASS.
    2. If not identical, line by line, number by number: each number that moved is listed with its relative
       difference. It is FLAGGED when it moved by more than TOL (0.1 %) AND by more than one unit of its last printed
       digit. A move of one unit in the last digit (GM 0.33 -> 0.34) is what rounding on another machine can do.
    3. Lines that differ in their words (not only in their numbers) are listed as they are.
Only the Python standard library is used. The reference is the output of main.py with inputs.py as published.
"""
import re
import subprocess
import sys
from pathlib import Path

REFERENCE = "reference_v4.15.txt"     # the stored run (main.py gives the same since v4.15); a release
                                      # that changes the results stores a new one
TOL = 0.001                           # 0.1 %: larger relative differences are flagged
SHOW = 40                             # at most this many differences are printed

HERE = Path(__file__).resolve().parent          # .../hold_capacity/checks (or the project folder itself, in Colab)
PROJECT = HERE if (HERE / "main.py").exists() else HERE.parent     # where main.py is
NUMBER = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?(?:[eE][-+]?\d+)?")


def run_main():
    """Run main.py in the project folder and return what it prints."""
    done = subprocess.run([sys.executable, "main.py"], cwd=PROJECT, capture_output=True, text=True)
    if done.returncode != 0:
        print(done.stderr)
        sys.exit("main.py stopped with an error: the copy is not complete (see the message above).")
    return done.stdout


def numbers(line):
    """The numbers in a line as (value, one unit of the last printed digit), e.g. '12,083' -> (12083, 1),
    '0.33' -> (0.33, 0.01); and the line with each number replaced by #."""
    vals = []
    for m in NUMBER.findall(line):
        text = m.replace(",", "").lstrip("+-").split("e")[0].split("E")[0]
        unit = 10.0 ** -len(text.split(".")[1]) if "." in text else 1.0
        vals.append((float(m.replace(",", "")), unit))
    return vals, NUMBER.sub("#", line)


def compare(new, ref):
    """List the differences between two printouts. Returns (moved numbers, flagged numbers, changed lines)."""
    a, b = ref.splitlines(), new.splitlines()
    moved, flagged, words = [], [], []
    if len(a) != len(b):
        words.append(f"the reference has {len(a)} lines, the new run {len(b)}")
    for i, (la, lb) in enumerate(zip(a, b), start=1):
        if la == lb:
            continue
        va, sa = numbers(la)
        vb, sb = numbers(lb)
        if sa != sb or len(va) != len(vb):
            words.append(f"line {i}:\n    reference: {la.strip()}\n    new run:   {lb.strip()}")
            continue
        for (x, unit), (y, _) in zip(va, vb):
            if x != y:
                rel = abs(y - x) / max(abs(x), 1e-12)
                item = f"line {i}: {x:g} -> {y:g} ({rel:.3%})"
                moved.append(item)
                if rel > TOL and abs(y - x) > unit * 1.0001:
                    flagged.append(item)
    return moved, flagged, words


def main():
    ref_file = HERE / REFERENCE
    new = run_main()
    if "--save" in sys.argv:
        ref_file.write_text(new)
        print(f"Saved the new run as {ref_file.name}. Record the change in CHANGELOG.txt.")
        return
    if not ref_file.exists():
        sys.exit(f"No reference run: {ref_file} is missing.")
    ref = ref_file.read_text()
    if new == ref:
        print(f"PASS: main.py gives the reference run {REFERENCE}, character for character.")
        return
    moved, flagged, words = compare(new, ref)
    print(f"main.py does NOT give the reference run {REFERENCE} character for character.")
    print(f"  numbers moved: {len(moved)}, flagged: {len(flagged)}; lines with other words: {len(words)}")
    for item in (flagged + words)[:SHOW]:
        print("  " + item)
    if not flagged and not words:
        print("PASS by number: every number that moved, moved by at most one unit of its last printed digit")
        print("(rounding on another machine). If you changed an input, this is a very small effect, not a pass.")
    else:
        print("FAIL: the results differ from the reference. Check inputs.py and the files you changed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
