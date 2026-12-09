"""a5: the program's light ship (stage3.light_ship) at the main dimensions of the 5 ships with a known light ship,
and the mean factor light ship / model (1.12, kept as a sensitivity: inputs.LS_CALIB)."""
import statistics as st
import _setup as S
import power, stage3

S.set_double_bottom(True)
r = S.quiet(S.design, S.NEW_X)
f = power.form(r["hull"])
#        name, L_BP, B, D, T summer, V (18 kn where the speed is not known, as d5_validation_matched), light ship, MCR, LNG, source
ships = [("R01 Containerships Nord (LNG)", 160.96, 26.9, 14.85, 9.6, 19.0, 9066, 10080, True, "D2 + register"),
         ("R02 Tropic Hope", 150.0, 24.5, 14.8, 10.5, 20.0, 7220, 14280, False, "D2, RINA Significant Ships 2018"),
         ("Vera Rambow (2008)", 155.4, 26.8, 14.0, 9.62, 18.0, 7155, None, False, "ships.jobmarineman.com, single source"),
         ("Elbblue ex Wes Amelie (2011)", 142.37, 23.4, 11.75, 8.0, 18.0, 4935, None, False, "ships.jobmarineman.com, single source"),
         ("Raquel S (2009)", 160.0, 27.66, 14.0, 9.51, 18.0, 8099, None, False, "ships.jobmarineman.com, single source")]
rat, err = [], []
for nm, L, B, D, Ts, V, LS, MCR, lng, src in ships:
    S.I.V = V
    T = 0.9 * Ts                                                       # design draught = 0.9 summer (Assumed)
    CB = 0.8217 * L ** 0.42 * B ** -0.3072 * T ** 0.1721 * V ** -0.6135   # Katsoulis, as the program
    P = MCR * S.I.ENGINE_LOAD if MCR else power.service(L, B, T, CB, f, V)["P"]
    nB = int(round((L - 36.7) / 6.55 / 2) * 2)
    ls = stage3.light_ship(L, B, D, T, CB, P, nB, tank=r["ship"]["tank"] if lng else 0.0)["LWT"]
    rat.append(LS / ls); err.append(ls / LS - 1)
    print(f"{nm:32s} ship {LS:6.0f} t  model {ls:6.0f} t  ({100 * (ls / LS - 1):+5.1f} %)   {src}")
S.I.V = 18.0
print(f"mean error of the model {100 * st.mean(err):+.1f} %  ->  factor 1 / (1 + mean error) = {1 / (1 + st.mean(err)):.3f}"
      f"  (ship/model per ship {min(rat):.3f}-{max(rat):.3f}); LS_CALIB 1.12 is tested as a sensitivity only")
