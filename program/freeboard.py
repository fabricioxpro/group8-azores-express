"""freeboard.py : the freeboard check of Stage 4, the same estimate as Freeboard_Basic.py (Week 4), as a function.

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    from freeboard import freeboard
    fb = freeboard(L_PP, B, D, T, C_B, C_WP)    # a dictionary: F_S [mm], T_max [m], margin [mm], bow height, ok

International Convention on Load Lines 1966/88 (ICLL), Annex I, type B ship (Papanikolaou 2026, section 2.19):
    F_S = F_0 + dF_Cb + dF_depth + dF_superstructures + dF_sheer        summer freeboard, mm
    T_max = D + t_deck - F_S                                            deepest allowed summer draught
    F_b                                                                  minimum bow height (Regulation 39)
The check: the draught of the ship, with its ballast, must not be deeper than T_max, and the bow must be high enough.
The superstructure, sheer and bow inputs are ASSUMED as in Freeboard_Basic.py: take them from your arrangement.
"""
import inputs as I

_DEFAULTS = dict(
    FB_TYPE="B",        # "A": liquid cargo in bulk only; "B": all other ships
    FB_LF=1.022,        # freeboard length / L_PP (0.96 of the waterline at 0.85 D, or stem to rudder stock) (ASSUMED)
    FB_C4=0.40,         # flare above the waterline, for C_B at 0.85 D: 0.25 small, 0.40 large (container ships)
    FB_TDECK=0.015,     # m, thickness of the deck stringer plate
    FB_E=0.07,          # effective length of enclosed superstructures / L: a forecastle of 0.07 L (ASSUMED)
    FB_FC_H=2.6,        # m, height of the forecastle above the freeboard deck (ASSUMED)
    FB_C_WF=0.78,       # waterplane coefficient of the fore body at 0.85 D (ASSUMED)
)
P = {k: getattr(I, k, v) for k, v in _DEFAULTS.items()}

TL = [24, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 210, 220, 230,
      240, 250, 260, 270, 280, 290, 300, 310, 320, 330, 340, 350, 360, 365]
TA = [200, 250, 334, 443, 573, 706, 841, 984, 1135, 1293, 1459, 1632, 1803, 1968, 2126, 2268, 2393, 2508, 2612,
      2705, 2792, 2875, 2946, 3012, 3072, 3128, 3176, 3220, 3262, 3298, 3331, 3358, 3382, 3406, 3425, 3433]
TB = [200, 250, 334, 443, 573, 721, 887, 1075, 1271, 1479, 1690, 1901, 2109, 2315, 2520, 2716, 2915, 3098, 3264,
      3430, 3586, 3735, 3880, 4018, 4152, 4276, 4397, 4513, 4630, 4736, 4844, 4955, 5055, 5160, 5260, 5303]


def _interp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[-1]


def freeboard(L_PP, B, D, T, C_B, C_WP=None):
    """Summer freeboard of a type B (or A) ship and the check of the draught T against it (Freeboard_Basic.py)."""
    L = P["FB_LF"] * L_PP
    E = P["FB_E"] * L
    d1 = 0.85 * D
    C_B1 = C_B + P["FB_C4"] * (d1 - T) / T * (1 - C_B)
    F0 = _interp(TL, TA if P["FB_TYPE"] == "A" else TB, min(L, 365))
    dF_short = 7.5 * (100 - L) * (0.35 - E / L) if (P["FB_TYPE"] == "B" and L < 100 and E / L < 0.35) else 0.0
    dF_cb = (F0 + dF_short) * (C_B1 + 0.68) / 1.36 - (F0 + dF_short) if C_B1 > 0.68 else 0.0
    R = L / 0.48 if L < 120 else 250.0
    dF_depth = (D - L / 15) * R if D > L / 15 else 0.0
    full = _interp([24, 85, 122], [350, 860, 1070], L)
    pct_B = [0, 5, 10, 15, 23.5, 32, 46, 63, 75.3, 87.7, 100]
    pct_A = [0, 7, 14, 21, 31, 41, 52, 63, 75.3, 87.7, 100]
    pct = _interp([i / 10 for i in range(11)], pct_A if P["FB_TYPE"] == "A" else pct_B, min(E / L, 1.0))
    dF_ss = -full * pct / 100
    k = L / 3 + 10
    deficiency = ((25 + 3 * 11.1 + 3 * 2.8) * k / 8 + (3 * 5.6 + 3 * 22.2 + 50) * k / 8) / 2
    dF_sheer = deficiency * (0.75 - E / (2 * L))
    F_S = max(50.0, F0 + dF_short + dF_cb + dF_depth + dF_ss + dF_sheer)
    T_max = D + P["FB_TDECK"] - F_S / 1000
    F_built = (D + P["FB_TDECK"] - T) * 1000
    x = L / 100
    F_b = (6075 * x - 1875 * x ** 2 + 200 * x ** 3) * (2.08 + 0.609 * C_B1 - 1.603 * P["FB_C_WF"] - 0.0129 * L / d1)
    bow = (D + P["FB_TDECK"] - T + P["FB_FC_H"]) * 1000
    return dict(F_S=F_S, T_max=T_max, F_built=F_built, margin=F_built - F_S, F_b=F_b, bow=bow,
                ok_draught=T <= T_max, ok_bow=bow >= F_b, ok=(T <= T_max) and (bow >= F_b))


if __name__ == "__main__":
    fb = freeboard(156.9 / 1.022 * 1.0, 24.91, 13.34, 9.42, 0.653)
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in fb.items()})
