"""lng_tank.py : the LNG fuel tank, one IMO type C tank on deck over the engine room

    from lng_tank import tank
    t = tank(lng, B, D)     # lng: t of LNG on board (deadweight.py); B, D of the ship. A dictionary, below.

The sizing chain (STU-D3.4):
    net volume    = LNG on board / LNG_RHO
    tank volume   = net volume / (LNG_FILL - LNG_HEEL)       loading limit (IGF Code 6.8) less the heel kept in it
    the tank      a horizontal cylinder lying athwartships, as long as the deck is wide less TANK_SIDE each side;
                  its diameter from the volume (the dished heads are left out)
    mass          TANK_T_M3 per m3 of tank volume, in the light ship (Stage 3); at the tank's centre in Stage 4
    TEU lost      the deck bays it stands on, from the aftmost bay over the engine room forward: they carry nothing
"""
from math import ceil, pi, sqrt
import inputs as I


def tank(lng, B, D):
    net = lng / I.LNG_RHO
    volume = net / (I.LNG_FILL - I.LNG_HEEL)
    side = max(I.TANK_SIDE, min(B / 5, 11.5)) if I.TANK_SIDE_IGF else I.TANK_SIDE   # G8: IGF 5.3.3.1
    length = B - 2 * side
    diameter = sqrt(4 * volume / (pi * length))
    bays = ceil((diameter + 2 * I.TANK_CLEAR_X) / I.bay)
    return dict(net=net, volume=volume, length=length, diameter=diameter, mass=I.TANK_T_M3 * volume,
                z=D + I.TANK_SADDLE + diameter / 2, bays=bays, side=side)                # G8: + side


def report(ship):
    """The LNG tank and the stores of a closed ship (STU-D3.4, D3.2)."""
    print(f"LNG TANK     {ship['lng']:.0f} t of LNG ({ship['vob']:g} round voyages): tank {ship['tank_m3']:.0f} m3, "
          f"{ship['tank_len']:.1f} m x {ship['tank_D']:.2f} m athwartships over the engine room, {ship['tank']:.0f} t "
          f"empty, centre {ship['tank_z']:.2f} m; {ship['tank_bays']} deck bay(s) taken: {ship['teu_lost']} TEU lost")
    print(f"STORES       {ship['stores']:.1f} t: " + ", ".join(f"{k.replace('_', ' ')} {v:.1f}"
                                                   for k, v in ship["stores_items"].items()))


if __name__ == "__main__":          # python lng_tank.py : the tank of the fuel of the starting power
    from deadweight import deadweight
    import stage1
    s1 = stage1.run(verbose=False)
    t = tank(deadweight(I.P_START)["lng"], s1["B"], s1["D"])
    print(f"LNG {t['net'] * I.LNG_RHO:.0f} t: {t['net']:.0f} m3 net, tank {t['volume']:.0f} m3, "
          f"{t['length']:.1f} m long x {t['diameter']:.2f} m diameter, {t['mass']:.0f} t empty, "
          f"centre {t['z']:.2f} m above the keel; "
          f"{t['bays']} deck bay(s) over the engine room taken")
