# D5 Validation Note: Group 8, Azores Express

PNSO 2026, Group 8. Written 8 Dec 2026. All numbers come from `d5/d5_validation.py` → `d5_output.txt`. The model being validated is the design of record, `program/group8_ship.json` (7 Dec 2026). Values are tagged **Given / Assumed / To be checked**.

## STU-D5.0 Basis of the validation (decided 8 Dec 2026)

- **Reference:** the 12 D2 reference ships only (`d2/d2_reference_ships.csv`, 1,000–1,809 TEU, built 2015–2026). The Papanikolaou App. A.3 fits are given as context only. The cross-check against the d3_model Rev 6 is not part of D5, because comparing one model with another is not validation.
- **Size basis:** TEU capacity (our 1,611 TEU). Container ships are volume carriers (Papanikolaou Table 1.9), and a DWT basis would penalise a ship that carries many TEU per tonne of deadweight.
- **Method:** for each quantity with at least 4 ships, a power fit $y = a\,\mathrm{TEU}^b$ by least squares on logarithms (as in D2, App. A.3), giving:
  - the error $e = y_\text{ours}/y_\text{fit} - 1$;
  - the scatter of the fit, $s = e^{\sigma} - 1$, where σ is the standard error of the log residuals with n − 2 degrees of freedom.

  We call $|e| \le s$ "inside the scatter". Quantities with fewer ships are compared ship by ship and tagged To be checked.
- **Data added to D2 for D5** (8 Dec; sources in the `d5_source` column):
  - hold TEU for R02, R03, R04, R12;
  - genset ratings for R02 and R12;
  - prices for R04, R05, R07, R10. Two of these are proxies (same yard, same size, same year) and two are published market estimates. All are To be checked.
  - No contract price was found for R01, and no lightship for any ship other than R02.

## STU-D5.1 Error per quantity

| Quantity | n | D2 fit at 1,611 TEU | Ours | Error e | Scatter s | Verdict |
|---|---|---|---|---|---|---|
| L_BP | 5 | 159.0 m | 180.8 m | +13.7 % | 2.3 % | outside the D2 range |
| B | 12 | 27.5 m | 27.08 m | −1.4 % | 3.2 % | inside |
| D | 8 | 14.2 m | 11.33 m | −20.2 % | 5.4 % | outside the D2 range |
| T summer | 10 | 9.5 m | 7.03 m | −26.2 % | 7.9 % | outside the D2 range |
| T design | 6 | 8.5 m | 7.03 m | −17.5 % | 3.5 % | outside the D2 range |
| DWT summer | 12 | 21,261 t | 13,518 t | −36.4 % | 14.6 % | outside the scatter |
| MCR at 18 kn (Assumed: P ∝ V³) | 7 | 10,830 kW | 9,623 kW | −11.1 % | 20.9 % | inside |
| Admiralty C = DWT^(2/3) V³ / MCR | 7 | 411 (mean) | 344 | −16.3 % | 21.7 % | inside |

Ship by ship (To be checked):

| Quantity | Reference | Ours | Error |
|---|---|---|---|
| Light ship per TEU | R02 6.29 t/TEU | 5.43 t/TEU | −13.7 % |
| Light ship / (L·B·D) | R02 0.133 t/m³ | 0.158 t/m³ | +18.8 % |
| Light ship / Δ (design draught) | R02 0.356 | 0.393 | +10.2 % |
| Δ per TEU (design draught) | R02 17.6 t/TEU | 13.8 t/TEU | −21.7 % |
| Installed genset power per reefer plug | R02 11.5, R12 13.1 (mean 12.3) kWe | 12.0 kWe (4 × 900 kWe, 300 plugs) | −2.6 % |
| Newbuilding price | R04 25, R05 28, R07 30, R10 34 MUSD (mean 29.2) | 54.0 MUSD (49.16 MEUR at FX 1.0989) | +85 % |

**Nearest ship.** R01 *Containerships Nord* is LNG dual-fuel, 1,380 TEU, 19 kn. Against it, ours has:
- B within 1 %;
- MCR −4.5 % (ours at 18.0 kn, R01 at 19.0 kn);
- T −27 % and DWT −33 %;
- GT −20 %.

**Context (App. A.3 fits at our DWT, course program):** L +27 %, B +17 %, T −20 %, Δ +17 %, LS +53 %. These point the same way as the D2 comparison and are larger, because the basis is DWT.

Figure: `d5/d5_validation.png` (our ship on the D2 scatter, with the band of the fit's scatter).

## STU-D5.2 Explanation and corrections

1. **Hull proportions: long and shallow (L +14 %, D −20 %, T −18 %; B matches). Explained, no correction to the model.**
   - D6 chose this hull freely (STU-D6.1). The D2-bounded D6 run found no feasible ship, so the D2 proportions could not be reached with our constraints.
   - The consequences show up in three places:
     - only 30 % of our TEU are in the hold, against 31–40 % on the D2 ships;
     - the hold packs less well (STU-D5.3);
     - the deck stack is tall on a low hull, which is the cause of the IS Code Part A failure in SP07 (deck edge at 17.5–19°).
   - **Correction for future work:** add the IS Code large-angle criteria to D6 as a constraint. That would push the optimiser towards a deeper hull, closer to the D2 ships.
2. **DWT −36 %. Explained, no correction.**
   - The D2 summer DWT is at scantling draught, for 14 t/TEU.
   - We are sized for the brief's 13,000 t of cargo at 10 t/TEU.
   - R02's design DWT (13,038 t) is close to ours (13,518 t).
3. **Light ship. To be checked; no correction.**
   - Per TEU we are 14 % lighter than R02. Per cubic number (L·B·D) we are 19 % heavier: a long, shallow hull has more steel per unit of volume.
   - With one ship this is not conclusive.
4. **Propulsion power: inside the D2 scatter, no correction.**
   - MCR at 18 kn is −11 % against a scatter of ±21 %.
   - The Holtrop & Mennen power (D3.3, SP02) is consistent with the market.
5. **Electric power: inside, no correction.** Installed genset power per reefer plug is within 3 % of R02 and R12.
6. **Newbuilding price: +85 %, outside the D2 range. Correction stated, not applied (decided 8 Dec 2026).**
   - The program prices the ship at a European cost basis: 30 €/h, 40 man-hours per tonne of steel, labour 29 % of the direct cost, and a price/cost factor of 1.355.
   - The D2 prices are from Chinese yards in 2018–2026.
   - The dual-fuel, LNG, cell-guide and shore-power extras are only 3.74 MEUR (8 % of the price), so the gap comes from the base cost.
   - Price escalation between the contract years is not applied (Assumed).
   - **Sensitivity**, exact: the yearly costs in `economics.py` do not depend on the price, so ΔRFR = CRF × Δprice / (TEU per year), with CRF 0.0937 and 87,229 TEU/year:

     | Price case | Price | RFR (now 511.2 €/TEU) | RFR_ship (now 239.1 €/TEU) |
     |---|---|---|---|
     | D2 mean | 29.2 MUSD = 26.6 MEUR | 487.0 (−4.7 %) | 214.9 (−10.1 %) |
     | D2 top | 34.0 MUSD = 30.9 MEUR | 491.7 (−3.8 %) | 219.6 (−8.2 %) |

   - The design choice of D6 does not depend on the price level. The D6 tornado already varies LABOUR_COST and STEEL_PRICE.

### Why the hull is long and shallow (checked 8 Dec 2026)

- **The D6 hull is the course Baseline A hull.** `program/baseline_A.json` (course v5.1, 5 Dec 2026) has the same design vector (s_H 0.322, add_row 1, add_tier 0, n 2, LCB −4 %) and the same L × B × D (180.8 × 27.08 × 11.33 m, 22 bays × 9 rows × 4 + 5 tiers). Our program changes (`GROUP8_CHANGES.txt`) move T from 6.92 to 7.03 m and the TEU from 1,670 to 1,611; none of them changed D6's choice.
- **No calculation error was found.** D6 takes the least MCR and, within 0.5 %, the most TEU. A long, shallow hull needs about 12 % less power at 18 kn. Given D2-like choices (x = 0.411, 1, 1, 2, −3 %), the same program closes at L 167.7 m, D 14.23 m, T 8.93 m, MCR 10,948 kW, 1,396 TEU: against the D2 fits L +9 %, B +2 %, D +1 %, T +6 %, MCR 0 %. The model reproduces the market when it is given market-like choices.
- **What D6 does not check:** IS Code large-angle stability (Stage 4 checks GM only), the SOLAS double bottom (h_DB 0.8 m kept, clinic Q1; with B/20 = 1.35 m Stage 4 rejects this hull, change 7), and an engine-room length for our engine (17.6 m, the Design Manual's 596 TEU feeder). Decided 8 Dec 2026: D6 not re-run; these are stated as limitations.
- **Against the D2 ships:**

  | | D2 ships (D known, n = 8) | Ours |
  |---|---|---|
  | Depth D | 14.1–14.8 m (R10 12.5 m) | 11.33 m |
  | Hold tiers that fit (program formula) | 5 (R10 4) | 4 |
  | B/D | 1.66–2.00 | 2.39 |
  | Deck ÷ hold TEU (n = 4) | 1.47–2.24 | 2.31 |
  | Freeboard at design draught | 4.5–6.6 m | 4.30 m |
  | Heel at which the deck edge immerses, atan(freeboard / (B/2)) | 20–28° | 18° |

  The D2 ships carry a similar deck-heavy stowage in a hull 3 m deeper. At their summer draught (14 t/TEU) their freeboard is 3.7–4.8 m, like ours, but at the design draught they keep 1–2 m more. Our ship uses all of its freeboard at the design load of 1,300 TEU × 10 t, which is why its GZ curve peaks at 20° (SP07).
- **The 5-tier alternative (not adopted):** x = (0.478, 0, 0, 2, −4 %) gives D 14.23 m, 1,317 TEU, MCR +1.5 %, RFR +0.3 %, and SP07 puts its deck edge at 30° and GZ peak at 31°. It still fails the IS area and weather criteria at GM 0.33 m, so it is a direction for future work, not a fix.

## STU-D5.3 Calibration of the hold utilisation k_U

- **Program definition:** k_U = hold TEU / (n_B · n_R · n_T).
  - Our closed ship: 486 / (22 × 9 × 4) = **0.614**.
  - Eq. (8), k_U = 0.5 C_B + 0.4, gives 0.740 at the assumed C_B 0.68, and 0.714 at our C_B 0.628.
  - So eq. (8) **overestimates k_U by 20 %** on our lines.
- **Comparison with the D2 ships.** The D2 ships' bay, row and tier counts are not published, so k_U* uses a continuous grid:
  - k_U* = hold TEU × v_slot / V_box, where v_slot = 6.55 × 2.54 × 2.909 = 48.4 m³ and V_box = L_cargo (B − 2 w_DH)(D − h_DB).
  - Ours: L_cargo = 22 bays × 6.55 m = 144.1 m. D2 ships: L_cargo = L_BP − 36.7 m, the program's end allowances (aft peak 4.0, engine room 17.6, fore peak 15.1 m; Assumed).
  - Results: R02 0.697, R03 0.783, R04 0.680, R12 0.808; mean **0.742**. Ours is 0.678 (−9 %), at the bottom of the D2 range: our hold packs about as well as the D2 holds.
  - Correction, 8 Dec 2026: a first version gave the D2 ships L_cargo = 0.675 L_BP (the ratios that the program does not use) and so overstated their k_U* (mean 0.847, ours −20 %).
- **Effect on D6: none.** Stage 1 with eq. (8) starts at 16 bays; with the calibrated 0.614 it starts at 20. Stage 2 adds two bays while the hold is short and never removes any, so both end at our 22 bays.
  - A k_U that is too high costs only extra rounds. One that is too low would fix a ship longer than needed.
- **Decision (8 Dec 2026):** report the calibrated k_U = 0.61 here and leave `program/stage1.py` unchanged.

## Summary

| Quantity | Result | Action |
|---|---|---|
| B | validated | none |
| MCR | validated | none |
| Electric power | validated | none |
| L, D, T | outside the D2 range | explained by the free D6 choice and linked to the SP07 stability failure; correction for future work is an IS constraint in D6 |
| DWT | below the D2 fit | explained by 10 t/TEU sizing |
| Light ship | 1 reference ship only | To be checked |
| Newbuilding price | +85 % | correction stated: RFR −4 to −5 % at D2 price levels |
| k_U | eq. (8) 20 % high; hold packing within 9 % of the D2 ships | calibrated to 0.61, no effect on D6 |

## Sources for the added D2 data

- RINA *Significant Ships of 2018*, p. 78 (Tropic Hope) and *of 2019*, p. 40 (KMTC Tokyo).
- reederei-nord.com (Topaz class); lomarshipping.com (Sabre Trader); rivieramm.com (Containerships Nord); bairdmaritime.com (Eco Maestro, Seaboard Legend).
- Price sources:
  - splash247.com and bairdmaritime.com (Pan Ocean 2 × 1,800 TEU at Hyundai Mipo, 2018);
  - container-news.com (Huanghai 1,800 TEU, 2021; X-Press 1,250 TEU methanol, 2022);
  - new-ships.com (Qingdao Yangfan 1,200 TEU, 2026).
- Full references per ship are in the `d5_source` column.
