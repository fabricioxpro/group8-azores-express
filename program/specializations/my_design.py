MY_DESIGN = {                     # G8 (9 Dec 2026): WinGD 5X62DF-S2.0, derated (SMCR); written as the explorer's block
    "V": 18.0,                       # kn, design (contract) speed (Key decision 2)
    "DESIGN_MARGIN": 0.05,           # on the predicted resistance (course ASSUMED)
    "SEA_MARGIN": 0.10,              # on the resistance, service / trial (Key decision 7)
    "ENGINE_MARGIN": 0.90,           # CSR / MCR (inputs.ENGINE_LOAD)
    "Z": 4, "D": 5.54, "PD": 1.15, "AE": 0.70,   # the propeller
    "ENGINE": {"name": "WinGD 5X62DF-S2.0 (SMCR 10,450 kW at 108.0 rpm)", "kw_cyl": 2090.0, "kw_cyl_gas": 2090.0, "rpm": 108.0,
               "n_min": 0.4, "cylinders": [5, 6, 7, 8], "direct": True,
               "points_diesel": [[40, 40], [70, 70], [100, 100]],
               "points_gas": [[40, 40], [70, 70], [100, 100]]},
    "N_CYL": 5,                      # cylinders chosen
    "GEAR": 1.00,                    # direct drive
}
# kw_cyl = SMCR / 5 (derated inside the X62DF-S2.0 field R1 2,110 kW/cyl at 108 rpm, R3 1,600 kW/cyl at 82 rpm; wingd.com,
# checked 7 Dec 2026). Gas rating = diesel rating (WinGD X-DF). Load diagram: constant torque from 40 % to 100 % speed
# (ASSUMED, a two-stroke's torque limit; WinGD's own load diagram to be checked).
