"""sp07_hull.py : the hull calculations of SP07 (Group 8, Azores Express; STU-SP07.3 to SP07.6)

G8 (7 Dec 2026). One engine, on the offsets of the course hull (make_hull.py: KCS by Lackenby, stretched to L, B, T, D),
for everything SP07 needs that the course Stage 4 does not have:
    upright, at any trim     displacement, LCB, KB, waterplane (AWP, LCF, I_T, I_L), KM, MCT
    equilibrium              the draughts at the AP and FP that float a weight W with its centre at LCG (free trim)
    buoyancy curve           the section areas along the ship at that waterline: the buoyancy of SP07.5
    heeled, free trim        the centre of buoyancy at a heel angle, hence KN and GZ (SP07.6), to any angle

THE METHOD (direct integration of the sections; Biran and Lopez-Pulido 2014, ch. 2 and 5; Tupper 2013, ch. 4 and 6)
    Each station i of make_hull has half-breadths b_i(z) on the waterlines z_j. Only the hull up to the deck at side D
    counts (Key decisions, 7 Dec 2026: no hatch coamings, forecastle or deckhouse; conservative).
    The water plane, heeled by phi to starboard (+y) and trimmed, is   z cos(phi) - y sin(phi) = d(x),
        d(x) = d_A + (d_F - d_A) x / L      (x from the AP; upright: d = the draught at x).
    In the strip at height z of station i, the hull spans -b <= y <= b; the water covers y >= y0 = (z cos phi - d) / sin phi.
    The submerged width is w = b - max(-b, min(b, y0)), its centre y_c = (max(-b, y0) + b) / 2. Then, by the trapezoid
    rule over z and x:
        A_i = int w dz,   V = int A dx,   x_B = int A x dx / V,   y_B = int int w y_c dz dx / V,   z_B = int int w z dz dx / V
    For phi = 0 the strip is wet if z <= d: the waterline is inserted as a sample so that the area is exact to the grid.
    The righting arm (heel to starboard, G at height KG and off the centreline by TCG):
        GZ = (y_B - TCG) cos(phi) + (z_B - KG) sin(phi)          KN = y_B cos(phi) + z_B sin(phi)
    At small angles GZ -> GM phi: checked against the course KM in sp07_check_hull().

DENSITY: the displacement is RHO_DISP x the moulded volume, RHO_DISP = 1.030 t/m3 = 1.025 (sea water) x 1.005 (shell
and appendages), the same factor as the course Stage 3 and Stage 4 (stage4.at_draught).
"""
import numpy as np

DZ_MAX = 0.07             # m, largest step between the waterlines of the integration (G8, 8 Dec 2026)
RHO_DISP = 1.030          # t/m3: sea water 1.025 x 1.005 shell and appendages (course Stage 3)
_trapz = getattr(np, "trapezoid", None) or np.trapz


class Hull:
    """The hull of make_hull, cut at the deck D, ready for the SP07 integrations."""

    def __init__(self, hull, D=None):
        self.L, self.B = hull["L"], hull["B"]
        self.D = hull["D"] if D is None else D
        x, y, z = hull["x"], hull["y"], hull["z"]
        keep = z < self.D - 1e-9
        yD = np.array([np.interp(self.D, z, y[i]) for i in range(len(x))])   # half-breadth at the deck
        self.x = x
        z0 = np.append(z[keep], self.D)                                     # waterlines up to the deck
        b0 = np.column_stack([y[:, keep], yD])                              # half-breadths (stations, waterlines)
        # G8 (8 Dec 2026): above the draught make_hull spaces its waterlines wider (0.11 m on the deeper hull); extra
        # waterlines, linear between those of make_hull, keep every step <= DZ_MAX so a heeled water plane that cuts a
        # strip is integrated as finely as the upright one (no change where the steps are already <= DZ_MAX)
        n = np.maximum(1, np.ceil(np.diff(z0) / DZ_MAX - 1e-9).astype(int))
        self.z = np.concatenate([np.linspace(z0[k], z0[k + 1], n[k] + 1)[:-1] for k in range(len(n))] + [z0[-1:]])
        self.b = np.array([np.interp(self.z, z0, b0[i]) for i in range(len(x))])
        # upright cumulative integrals from the keel: area and vertical moment of each section up to z_j
        w, zz = 2 * self.b, self.z
        dz = np.diff(zz)
        self.cA = np.concatenate([np.zeros((len(x), 1)),
                                  np.cumsum((w[:, 1:] + w[:, :-1]) / 2 * dz, axis=1)], axis=1)
        self.cM = np.concatenate([np.zeros((len(x), 1)),
                                  np.cumsum((w[:, 1:] * zz[1:] + w[:, :-1] * zz[:-1]) / 2 * dz, axis=1)], axis=1)

    # ---- upright, any trim -------------------------------------------------------------------------------------------
    def _at(self, arr, zw):
        """Linear interpolation of arr (stations, waterlines) at the height zw (one per station)."""
        zw = np.clip(zw, self.z[0], self.z[-1])
        j = np.clip(np.searchsorted(self.z, zw) - 1, 0, len(self.z) - 2)
        t = (zw - self.z[j]) / (self.z[j + 1] - self.z[j])
        i = np.arange(len(self.x))
        return arr[i, j] * (1 - t) + arr[i, j + 1] * t

    def waterline(self, T_A, T_F):
        """Height of the water at each station for draughts T_A at the AP (x = 0) and T_F at the FP (x = L)."""
        return T_A + (T_F - T_A) * self.x / self.L

    def upright(self, T_A, T_F, KG=None):
        """Hydrostatics at the trimmed waterline T_A (AP), T_F (FP). x from the AP, m.
        Returns dict(V, Delta, LCB, KB, AWP, LCF, IT, IL, BM, BML, KM, MCT (if KG), A = section areas, zw)."""
        zw = self.waterline(T_A, T_F)
        A = self._at(self.cA, zw)                                          # section areas, m2
        M = self._at(self.cM, zw)                                          # their vertical moments, m3
        V = _trapz(A, self.x)
        LCB = _trapz(A * self.x, self.x) / V
        KB = _trapz(M, self.x) / V
        bw = self._at(self.b, zw)                                          # half-breadth at the waterline
        AWP = 2 * _trapz(bw, self.x)
        LCF = 2 * _trapz(bw * self.x, self.x) / AWP
        IT = 2 / 3 * _trapz(bw ** 3, self.x)
        IL = 2 * _trapz(bw * self.x ** 2, self.x) - AWP * LCF ** 2
        out = dict(V=V, Delta=RHO_DISP * V, LCB=LCB, KB=KB, AWP=AWP, LCF=LCF, IT=IT, IL=IL,
                   BM=IT / V, BML=IL / V, KM=KB + IT / V, A=A, zw=zw, T_A=T_A, T_F=T_F,
                   T_mid=(T_A + T_F) / 2, trim=T_A - T_F)
        if KG is not None:
            out["MCT"] = RHO_DISP * V * (KB + IL / V - KG) / (100 * self.L)   # t m per cm of trim
        return out

    def float_at(self, W, LCG, guess=None, tol_W=0.5, tol_x=0.005):
        """Free-trim equilibrium: the draughts T_A, T_F at which the ship of W t with its centre at LCG (m from the AP)
        floats with Delta = W and LCB = LCG (Newton, two unknowns). Returns upright() at that waterline."""
        T = guess if guess is not None else (self.z[len(self.z) // 2],) * 2
        p = np.array(T, float)
        for _ in range(40):
            h = self.upright(*p)
            r = np.array([h["Delta"] - W, (h["LCB"] - LCG) * h["Delta"]])
            if abs(r[0]) < tol_W and abs(h["LCB"] - LCG) < tol_x:
                return h
            J = np.zeros((2, 2))
            for k in range(2):
                q = p.copy(); q[k] += 0.01
                hk = self.upright(*q)
                J[:, k] = ([hk["Delta"] - h["Delta"], (hk["LCB"] - LCG) * hk["Delta"] - r[1]])
            J /= 0.01
            p = p - np.linalg.solve(J, r)
        raise RuntimeError(f"float_at: no equilibrium for W {W:.0f} t, LCG {LCG:.2f} m (last T_A {p[0]:.2f}, "
                           f"T_F {p[1]:.2f} m)")

    # ---- heeled, free trim -------------------------------------------------------------------------------------------
    def heeled(self, phi_deg, d_A, d_F):
        """Volume and centre of buoyancy (x_B, y_B, z_B) at heel phi (degrees, to starboard) for the water plane
        z cos(phi) - y sin(phi) = d(x), d linear from d_A (AP) to d_F (FP). Hull up to the deck D only."""
        phi = np.radians(phi_deg)
        c, s = np.cos(phi), np.sin(phi)
        d = (d_A + (d_F - d_A) * self.x / self.L)[:, None]
        b, z = self.b, self.z[None, :]
        if s < 1e-9:
            return self.upright(d_A, d_F)                                 # upright: exact waterline
        y0 = (z * c - d) / s                                              # the water covers y >= y0
        lo = np.clip(y0, -b, b)
        w = b - lo                                                         # submerged width of the strip
        yc = (lo + b) / 2                                                  # its centre
        A = _trapz(w, self.z, axis=1)
        My = _trapz(w * yc, self.z, axis=1)
        Mz = _trapz(w * z, self.z, axis=1)
        V = _trapz(A, self.x)
        return dict(V=V, Delta=RHO_DISP * V, LCB=_trapz(A * self.x, self.x) / V,
                    TCB=_trapz(My, self.x) / V, KB=_trapz(Mz, self.x) / V, A=A)

    def gz_curve(self, W, LCG, KG, angles, TCG=0.0, start=None):
        """GZ at each heel angle (degrees) for the ship of W t, centre at LCG, KG, TCG; free trim (the water plane
        is found at every angle so that Delta = W and LCB = LCG). Also KN. Returns a list of dicts
        (phi, GZ, KN, d_A, d_F, x_B, y_B, z_B)."""
        up = start or self.float_at(W, LCG)
        p = np.array([up["T_A"], up["T_F"]], float)
        out = []
        for a in angles:
            ph = np.radians(a)
            if a == 0:
                h = self.float_at(W, LCG, guess=p)
                out.append(dict(phi=0.0, GZ=-TCG, KN=0.0, d_A=h["T_A"], d_F=h["T_F"], x_B=h["LCB"], y_B=0.0,
                                z_B=h["KB"]))
                continue
            for _ in range(40):
                h = self.heeled(a, *p)
                r = np.array([h["Delta"] - W, (h["LCB"] - LCG) * h["Delta"]])
                if abs(r[0]) < 0.5 and abs(h["LCB"] - LCG) < 0.005:
                    break
                J = np.zeros((2, 2))
                for k in range(2):
                    q = p.copy(); q[k] += 0.01
                    hk = self.heeled(a, *q)
                    J[:, k] = [hk["Delta"] - h["Delta"], (hk["LCB"] - LCG) * hk["Delta"] - r[1]]
                J /= 0.01
                p = p - np.linalg.solve(J, r)
            else:
                raise RuntimeError(f"gz_curve: no equilibrium at {a} deg")
            KN = h["TCB"] * np.cos(ph) + h["KB"] * np.sin(ph)
            out.append(dict(phi=float(a), GZ=KN - KG * np.sin(ph) - TCG * np.cos(ph), KN=KN, d_A=p[0], d_F=p[1],
                            x_B=h["LCB"], y_B=h["TCB"], z_B=h["KB"]))
        return out
