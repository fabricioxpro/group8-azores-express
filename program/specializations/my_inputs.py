"""my_inputs.py : the group's own values for the inputs of SP02 and SP03 that you may change

Remove the # in front of a line, put your value, save, and run again. The draft marks your values GROUP.
SP02: the margins (design, sea, engine) come from my_design.py once you have pasted your design there.
SP03: the load table, simultaneity factors, design margin and plant come from my_loads.xlsx.
"""
MINE = {
    # ---- SP02 propulsion ----
    # "SEA_MARGIN": 0.15,        # sea margin on the resistance, 0.10-0.30
    # "ENGINE_MARGIN": 0.90,     # CSR / MCR, 0.80-0.95
    # "DESIGN_MARGIN": 0.05,     # on the predicted calm-water resistance, 0-0.15
    # "LRM": 0.05,               # light-running margin you aim at, 0.03-0.08
    # "GAS_TORQUE": 0.90,        # course rule for an engine without gas-mode points, 0.70-1.00
    # "SHAFT_SIGMA_B": 600.0,    # tensile strength of the shaft steel, N/mm2, 400-600
    # "ETA_PTI": 0.92,           # PTI: shaft kW / electric kW, 0.85-0.97
    # ---- SP03 electrical load balance ----
    # "MAX_SET_LOAD": 0.85,      # highest load per running genset, 0.70-0.95
    # "MIN_SET_LOAD": 0.40,      # lowest advisable load per running genset, 0.20-0.60
    # "SET_KG_KW": 17.0,         # genset mass per kW, when the plant sheet gives no mass, 8-30
    # "CARGO_SHARE": 0.85,       # share of the berth time with cargo work, 0.50-1.00
    # "HVAC_KW_M2": 0.20,        # air conditioning per m2 of accommodation, 0.05-0.50
    # "FGSS_KW": 90.0,           # LNG fuel-gas supply system, kW, 20-300
}
