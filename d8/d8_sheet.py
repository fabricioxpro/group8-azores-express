"""d8_sheet.py : drawing tools shared by d8_ga.py and d8_lines.py (ezdxf).

The DXF is drawn in millimetres of the paper (an A3 sheet is 420 x 297 units), so it opens in any CAD program at the
right size and prints 1:1. Each view converts ship metres to paper millimetres with its own scale, and its dimensions
carry DIMLFAC = 1 / (mm per m), so every dimension reads the true length in metres. Move or stretch the geometry in
CAD and the dimension values follow.

    sheet = Sheet("A3")                       # new drawing with the layers, text style and border
    v = View(sheet, origin=(20, 200), scale=500, axes="xz")
    v.line([(0, 0), (180.8, 0)], "HULL")      # ship coordinates in metres
    v.hdim(0, 180.8, at=-4, ref=0)            # dimension AP to FP, 4 m below the base line
    sheet.save("drawing")                     # drawing.dxf, drawing.pdf, drawing.png
"""
import builtins

import ezdxf
from ezdxf.enums import TextEntityAlignment
from ezdxf.addons.drawing import Frontend, RenderContext, config, layout, pymupdf
from pymupdf import open as fitz_open

FONT = "arial.ttf"          # Liberation Sans or DejaVu stand in for it where Arial is not installed

# layer: (colour ACI, linetype, lineweight in 1/100 mm)
LAYERS = {
    "SHEET": (7, "CONTINUOUS", 50),
    "SHEET_THIN": (7, "CONTINUOUS", 18),
    "HULL": (7, "CONTINUOUS", 50),
    "DECK": (7, "CONTINUOUS", 35),
    "STRUCTURE": (7, "CONTINUOUS", 25),
    "BHD_WT": (1, "CONTINUOUS", 50),
    "BHD_SUPPORT": (8, "DASHED", 18),
    "HATCH": (8, "CONTINUOUS", 18),
    "CONT_HOLD": (5, "CONTINUOUS", 13),
    "CONT_DECK": (5, "CONTINUOUS", 13),
    "DECKHOUSE": (7, "CONTINUOUS", 35),
    "MACHINERY": (8, "DASHED", 18),
    "TANKS": (8, "CONTINUOUS", 13),
    "LNG": (30, "CONTINUOUS", 35),
    "WATERLINE": (5, "DASHDOT", 25),
    "SIGHT_LINE": (3, "DASHED", 25),
    "CENTRELINE": (8, "DASHDOT", 13),
    "HIDDEN": (8, "HIDDEN", 13),
    "LINES": (7, "CONTINUOUS", 25),
    "GRID": (8, "CONTINUOUS", 9),
    "FILL": (9, "CONTINUOUS", 0),
    "DIM": (7, "CONTINUOUS", 13),
    "TEXT": (7, "CONTINUOUS", 18),
}

SIZES = {"A3": (420.0, 297.0), "A2": (594.0, 420.0)}


class Sheet:
    def __init__(self, size="A3"):
        self.w, self.h = SIZES[size]
        self.doc = ezdxf.new("R2018", setup=["linetypes"])
        self.doc.units = ezdxf.units.MM
        self.doc.header["$LTSCALE"] = 1.0
        self.doc.header["$LWDISPLAY"] = 1
        self.doc.styles.new("STD", dxfattribs={"font": FONT})
        for name, (colour, lt, lw) in LAYERS.items():
            self.doc.layers.add(name, color=colour, linetype=lt, lineweight=lw)
        self.msp = self.doc.modelspace()
        self.styles = {}
        self.border()

    def dimstyle(self, mm_per_m, text=1.8):
        """One dimension style per scale: arrows, text above the line, values in metres with two decimals."""
        name = f"M{mm_per_m:g}".replace(".", "_")
        if name not in self.styles:
            self.doc.dimstyles.new(name, dxfattribs=dict(
                dimtxt=text, dimasz=1.4, dimexo=0.8, dimexe=1.0, dimgap=0.6, dimdec=2, dimtad=1, dimtih=0, dimtoh=0,
                dimlfac=1.0 / mm_per_m, dimtxsty="STD", dimclrd=7, dimclre=7, dimclrt=7, dimdsep=ord("."),
                dimatfit=3, dimtmove=0, dimblk="", dimzin=0))
            self.styles[name] = True
        return name

    # ---- plain sheet drawing, in paper mm -------------------------------------------------------------------------
    def line(self, pts, layer="SHEET_THIN", closed=False):
        self.msp.add_lwpolyline(pts, close=closed, dxfattribs={"layer": layer})

    def rect(self, x0, y0, x1, y1, layer="SHEET_THIN"):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, closed=True)

    def text(self, x, y, s, h=2.0, align="ML", layer="TEXT", rot=0.0):
        a = {"ML": TextEntityAlignment.MIDDLE_LEFT, "MC": TextEntityAlignment.MIDDLE_CENTER,
             "MR": TextEntityAlignment.MIDDLE_RIGHT, "BL": TextEntityAlignment.BOTTOM_LEFT,
             "BC": TextEntityAlignment.BOTTOM_CENTER, "BR": TextEntityAlignment.BOTTOM_RIGHT,
             "TL": TextEntityAlignment.TOP_LEFT, "TC": TextEntityAlignment.TOP_CENTER,
             "TR": TextEntityAlignment.TOP_RIGHT}[align]
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": "STD"})
        t.set_placement((x, y), align=a)
        return t

    def fill(self, pts, rgb, layer="FILL"):
        h = self.msp.add_hatch(dxfattribs={"layer": layer})
        h.rgb = rgb
        h.paths.add_polyline_path(pts, is_closed=True)
        return h

    def border(self):
        m = 10.0
        self.rect(0, 0, self.w, self.h, "SHEET_THIN")          # trimmed sheet edge (also fixes the PDF extents)
        self.rect(m, m, self.w - m, self.h - m, "SHEET")

    def table(self, x, y_top, rows, widths, h=1.9, row_h=3.6, head=True, right=()):
        """A simple ruled table; rows are lists of strings, the first row is the header when head is True.
        The columns in `right` are right aligned (numbers). Returns the bottom y."""
        total = sum(widths)
        y = y_top
        for i, row in enumerate(rows):
            y1 = y - row_h
            self.line([(x, y1), (x + total, y1)], "SHEET_THIN")
            cx = x
            for j, (cell, w) in enumerate(zip(row, widths)):
                bold = head and i == 0
                if j in right and not bold:
                    self.text(cx + w - 1.0, (y + y1) / 2, cell, h, "MR")
                else:
                    self.text(cx + 1.0, (y + y1) / 2, cell, h * (1.05 if bold else 1.0), "ML")
                cx += w
            y = y1
        self.rect(x, y, x + total, y_top, "SHEET_THIN")
        cx = x
        for w in widths[:-1]:
            cx += w
            self.line([(cx, y), (cx, y_top)], "SHEET_THIN")
        return y

    def title_block(self, x0, y0, w, fields):
        """Title block at (x0, y0) bottom left, width w. fields: list of rows, each a list of (label, value, width share)."""
        row_h = [9.0, 9.0, 7.0, 7.0, 7.0]
        y = y0 + sum(row_h[:len(fields)])
        top = y
        for row, rh in zip(fields, row_h):
            y1 = y - rh
            self.line([(x0, y1), (x0 + w, y1)], "SHEET")
            cx = x0
            for label, value, share in row:
                cw = w * share
                if cx > x0:
                    self.line([(cx, y1), (cx, y)], "SHEET_THIN")
                self.text(cx + 0.8, y - 0.8, label, 1.3, "TL")
                big = rh > 8
                self.text(cx + 0.8, y1 + 1.2, value, 3.0 if big else 2.0, "BL")
                cx += cw
            y = y1
        self.rect(x0, y0, x0 + w, top, "SHEET")

    # ---- output ---------------------------------------------------------------------------------------------------
    def save(self, path_no_ext, png_dpi=200):
        """Writes the DXF (editable), and a PDF and a PNG at the exact paper size (scale 1:1 on the sheet)."""
        self.doc.saveas(path_no_ext + ".dxf")
        ctx = RenderContext(self.doc)
        backend = pymupdf.PyMuPdfBackend()
        cfg = config.Configuration(background_policy=config.BackgroundPolicy.WHITE,
                                   color_policy=config.ColorPolicy.COLOR,
                                   lineweight_policy=config.LineweightPolicy.ABSOLUTE,
                                   line_policy=config.LinePolicy.ACCURATE,
                                   min_lineweight=0.09)
        # the PyMuPDF backend cuts the page size to whole points (A3 becomes 419.8 mm wide and the drawing shrinks by
        # 0.05 %); keep the fractions so that the PDF is at the true scale
        pymupdf.int = _keep_float
        Frontend(ctx, backend, config=cfg).draw_layout(self.msp, finalize=True)
        page = layout.Page(self.w, self.h, layout.Units.mm, margins=layout.Margins.all(0))
        settings = layout.Settings(fit_page=False, scale=1.0)
        with open(path_no_ext + ".pdf", "wb") as f:
            f.write(backend.get_pdf_bytes(page, settings=settings))
        del pymupdf.int
        pdf = fitz_open(path_no_ext + ".pdf")                  # the PNG is a picture of the PDF page
        pdf[0].get_pixmap(dpi=png_dpi).save(path_no_ext + ".png")


def _keep_float(v, *base):
    return v if isinstance(v, float) and not base else builtins.int(v, *base)


class View:
    """Ship metres to paper mm. axes "xz" profile (x forward to the right), "xy" plan (x to the right, starboard
    up when flip_y is False), "yz" section (y to the right, looking forward: starboard on the right)."""

    def __init__(self, sheet, origin, scale, axes="xz", flip_y=False, title=None):
        self.s = sheet
        self.ox, self.oy = origin
        self.k = 1000.0 / scale                 # mm of paper per m of ship
        self.scale = scale
        self.axes = axes
        self.sign = -1.0 if flip_y else 1.0
        self.dim = sheet.dimstyle(self.k)

    def p(self, a, b):
        return (self.ox + a * self.k, self.oy + self.sign * b * self.k)

    def line(self, pts, layer, closed=False):
        self.s.line([self.p(a, b) for a, b in pts], layer, closed)

    def rect(self, a0, b0, a1, b1, layer):
        self.line([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], layer, closed=True)

    def fill(self, pts, rgb):
        return self.s.fill([self.p(a, b) for a, b in pts], rgb)

    def circle(self, a, b, r, layer):
        self.s.msp.add_circle(self.p(a, b), r * self.k, dxfattribs={"layer": layer})

    def arc(self, a, b, r, start, end, layer):
        self.s.msp.add_arc(self.p(a, b), r * self.k, start, end, dxfattribs={"layer": layer})

    def text(self, a, b, s, h=1.8, align="MC", layer="TEXT", rot=0.0):
        x, y = self.p(a, b)
        return self.s.text(x, y, s, h, align, layer, rot)

    def hdim(self, a1, a2, at, ref=None, text=None, b1=None, b2=None):
        """Horizontal dimension from a1 to a2 (ship m); the dimension line at height `at` (ship m). The extension lines
        start at b1, b2 (ship m, default `ref`, default `at`)."""
        ref = at if ref is None else ref
        b1 = ref if b1 is None else b1
        b2 = ref if b2 is None else b2
        d = self.s.msp.add_linear_dim(base=self.p(a1, at), p1=self.p(a1, b1), p2=self.p(a2, b2), angle=0,
                                      dimstyle=self.dim, text=text if text else "<>",
                                      dxfattribs={"layer": "DIM"})
        d.render()

    def vdim(self, b1, b2, at, ref=None, text=None, a1=None, a2=None):
        """Vertical dimension from b1 to b2 (ship m) with the dimension line at a = `at`."""
        ref = at if ref is None else ref
        a1 = ref if a1 is None else a1
        a2 = ref if a2 is None else a2
        d = self.s.msp.add_linear_dim(base=self.p(at, b1), p1=self.p(a1, b1), p2=self.p(a2, b2), angle=90,
                                      dimstyle=self.dim, text=text if text else "<>",
                                      dxfattribs={"layer": "DIM"})
        d.render()

    def label(self, a, b, s, to=None, h=1.8, align="ML"):
        """Text at (a, b); with `to`, a leader line from the text to the point `to` (ship m) with a small dot."""
        if to is not None:
            x0, y0 = self.p(a, b)
            x1, y1 = self.p(*to)
            self.s.line([(x0, y0), (x1, y1)], "DIM")
            self.s.msp.add_circle((x1, y1), 0.35, dxfattribs={"layer": "DIM"})
            dx = 0.8 if align.endswith("L") else (-0.8 if align.endswith("R") else 0.0)
            return self.s.text(x0 + dx, y0, s, h, align)
        return self.text(a, b, s, h, align)

    def title(self, a, b, s, scale_text=True, h=3.0):
        x, y = self.p(a, b)
        t = s + (f"   1:{self.scale}" if scale_text else "")
        self.s.text(x, y, t, h, "BL")
        w = len(t) * h * 0.62
        self.s.line([(x, y - 0.8), (x + w, y - 0.8)], "SHEET")
