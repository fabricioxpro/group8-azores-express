"""d8_check_dims.py : reads the DXF drawings back and checks every dimension against the geometry.

For each DIMENSION it measures the distance between its two definition points on the paper, turns it into metres
with the view's scale (DIMLFAC of its style) and compares it with the number written on the drawing. A dimension
whose text was typed in (like "L_BP = 180.80" or "5.42 = B/5") must carry the measured value; one with no typed
text shows the measured value by itself. It also checks the A3 sheet size.

    python d8_check_dims.py          prints one line per dimension and a summary; exit code 1 if any is off
"""
import os
import re
import sys

import ezdxf

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["GA_sheet1.dxf", "GA_sheet2.dxf", "LINES_plan.dxf"]


def check(path):
    doc = ezdxf.readfile(path)
    bad, n = 0, 0
    for d in doc.modelspace().query("DIMENSION"):
        p1, p2 = d.dxf.defpoint2, d.dxf.defpoint3
        angle = d.dxf.get("angle", 0.0)
        style = doc.dimstyles.get(d.dxf.dimstyle)
        lfac = style.dxf.dimlfac
        paper = abs(p2.x - p1.x) if abs(angle) < 1 else abs(p2.y - p1.y)
        metres = paper * lfac
        text = d.dxf.get("text", "<>")
        shown = f"{metres:.2f}" if text in ("", "<>") else text
        numbers = [float(x) for x in re.findall(r"\d+\.\d+", text.replace(",", ""))]
        ok = True
        if text not in ("", "<>"):
            ok = any(abs(x - metres) < 0.006 for x in numbers)        # the typed number is the measured one
        n += 1
        if not ok:
            bad += 1
        print(f"  {'ok ' if ok else 'BAD'}  1:{1000 * lfac:.0f}  measured {metres:8.3f} m"
              f"   drawn as '{shown}'")
    page = [e for e in doc.modelspace().query("LWPOLYLINE") if e.dxf.layer == "SHEET_THIN"][0]
    xs = [p[0] for p in page.get_points()]
    ys = [p[1] for p in page.get_points()]
    size = (max(xs) - min(xs), max(ys) - min(ys))
    return n, bad, size


def main():
    total_bad = 0
    for f in FILES:
        print(f)
        n, bad, size = check(os.path.join(HERE, f))
        print(f"  {n} dimensions, {bad} off; sheet {size[0]:.1f} x {size[1]:.1f} mm "
              f"({'A3' if size == (420.0, 297.0) else 'NOT A3'})")
        total_bad += bad
    print("ALL DIMENSIONS AGREE WITH THE GEOMETRY" if total_bad == 0 else f"{total_bad} DIMENSIONS DISAGREE")
    sys.exit(1 if total_bad else 0)


if __name__ == "__main__":
    main()
