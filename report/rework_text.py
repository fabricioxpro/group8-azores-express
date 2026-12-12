"""Rework the D1-D7 paragraphs filled on 10 Dec (fill_gaps.py) into plainer group wording.

Same facts and numbers; only the wording changes. Each paragraph is found by the start of
its 10 Dec text, so the script stops if the report has changed in between.
Backup: report/backup/Group8_Report_before_rewording_2026-12-12.docx
Run: python3 report/rework_text.py
"""
import sys
import docx

REPORT = "report/Group8_Report.docx"

NEW = {
"The owner's requirements are those of the brief":
"The owner's requirements come from the brief (0.2 Owner's Requirements, p. 4) and our scope sheet (0.5). The owner asks for a gearless container ship with the superstructure forward and the engine room aft, carrying 1,300 TEU at 10 t each. It is dual-fuel on LNG with a single shaft, makes 18–19 kn and sails one round voyage a week Lisbon – Ponta Delgada – Praia da Vitória – Lisbon. A PTI must give a get-home speed of 7–8 kn, and the ship is classed by Bureau Veritas under the Portuguese flag. The brief does not give the port restrictions, so we looked them up ourselves.",

"Port limits and their sources.":
"We took the port limits from the terminal and port-authority documents. In Lisbon, the Alcântara container terminal (Yilport Liscont) has berth 1, 400 m long with 14.5 m draught, so Lisbon does not limit the ship. The commercial quay at Ponta Delgada (berth −12 m; Portos dos Açores, Edital 813/2017) is 565 m long and allows 10.5 m draught. Praia da Vitória (berth −12 m; Edital 244/2016) has 350 m of quay and allows 10.0 m draught and 270 m length. Praia da Vitória is the binding port, so we set the design draught limit at 10.0 m (Key decisions). We assumed the depths refer to chart datum, so the limits hold at any tide (Assumed). At both Azores ports a ship longer than about 150–160 m counts as restricted in manoeuvrability, which sets the pilotage and tugs used in D4.1. Since the ship is gearless it relies on the shore cranes; whether their outreach covers 11 rows (27.1 m) still has to be confirmed with the terminals (To be checked).",

"Distances: great-circle legs":
"The great-circle distances of the three legs are 778.9, 87.9 and 836.5 nm (d1/d1_route_distances.py), 1,703.3 nm per round voyage. A route through waypoints gives 1,710.7 nm. The program uses the course voyage model's 780 + 92 + 837 = 1,709 nm, which is close to both.",

"The contract speed of 18.0 kn is reached in service":
"In service, with a fouled hull and a 10 % sea margin, the ship reaches the 18.0 kn contract speed at 90 % MCR. On trial it makes 18.53 kn (+3 %), and 19.13 kn at the MCR. Papanikolaou (2026, 1.3.5) notes that there is usually no penalty within about 2 % of the contracted speed, so we have about 0.5 kn in hand. With the SP02 propeller and engine the figures are 18.72 kn on trial and 18.05 kn in service at the CSR (D9 SP02).",

"The week needs only 15.44 kn":
"Keeping the weekly schedule needs only 15.44 kn. At that speed the engine runs at 53 % MCR for propulsion alone, or 72 % with the shaft generator. A low-pressure two-stroke dual-fuel engine has its lowest SFOC and methane slip at high load, and both get worse at part load because of the Otto-cycle combustion. Taking the electric load from the shaft generator keeps the engine near 72 % at sea; this is the main reason behind Key decision 6. The program uses a constant SFOC and slip (D7.1), so it misses this part-load penalty, which we list as a limitation.",

"D6 searched the interval from 1 to 4 round voyages.":
"D6 tried bunkering intervals of 1 to 4 round voyages. For our hull, bunkering every voyage gives the lowest RFR. The 377 m³ tank takes one deck bay (33 TEU), and each extra voyage between bunkerings makes the tank bigger: with N = 2 it would be about 1.8 times larger, around 670 m³, with some 145 t more empty tank, and it would take more deck slots. The price is 50.7 bunkering calls a year at 15,000 € each (Assumed), and the ship depends on getting LNG in Lisbon every week.",

"LNG supply in mainland Portugal:":
"LNG supply on the Portuguese mainland is still limited. Leixões has had permanent truck-to-ship bunkering since September 2025, and Sines did its first ship-to-ship bunkering of a container ship in July 2025. We found no LNG supply reported at Lisbon (To be checked with the port authority, APL). Until Lisbon has one, the weekly bunkering needs trucks at the berth or a bunker vessel from Sines. If a bunkering is missed, the ULSFO back-up for one round voyage (Key decision 9) covers it.",

"The group collected 13 gearless container ships":
"We collected 13 gearless container ships of 1,000–1,809 TEU built between 2015 and 2026. One is LNG dual-fuel (R01 Containerships Nord) and two are methanol dual-fuel (R07 Eco Maestro, R15 NCL Vestland). We dropped the ships we could not verify from a source (R06, R09), and the TEU figures of R13 and R14 are nominal (To be checked). Eight ships are more than five years old (2015–2020). We kept them because we could not find enough recent ships of 1,400–1,800 TEU; this is one of the weak points in D5.",

"The group fitted power laws":
"We fitted power laws y = a x^b to our own reference ships (table below) and read them at the brief's first-estimate deadweight (13,000 t of cargo / 0.75 = 17,333 t) and at 1,300 TEU. For comparison, Appendix A.3 (Kalokairinos) at the same deadweight gives LBP 156.9 m, B 24.91 m, D 13.34 m, T 9.423 m, light ship 7,175 t and C_B 0.6646. L, D and T fall inside our 95 % bands, but the beam is narrower (24.9 m against our 26.4 m). Our depth fit is poor (R² 0.34), which makes sense: a feeder's depth follows the number of hold tiers, not the deadweight. When we bounded the D6 search by these bands, no feasible ship was left (program/d2_bounds.py), so the chosen ship lies outside them in length and draught (D5).",

"Against the reference ships (L/B on LOA":
"Compared with the reference ships (L/B on LOA 5.4–6.5, B/T 2.3–3.4, B/D 1.7–2.3, design draughts 8.1–10.5 m), the Azores Express is long and slender with a shallow draught: L/B 6.68, B/T 3.91, B/D 1.83, T 6.93 m. Two choices explain this. The objective of least propulsion power (R14) pushes the length up; at 18 kn the Froude number drops to 0.218, where the wave resistance is small. The IS Code check we added to D6 (Key decision 3) pushes the depth up, since the fifth hold tier lowers the centre of gravity of the cargo and moves the deck-edge immersion to 31–36°. The ship is volume-limited (9.5 t of deadweight per TEU), so the draught from the displacement balance is only 6.93 m. This is well below the 10.0 m limit at Praia da Vitória, so the port limit does not bind (the freeboard draught is 10.43 m). C_B 0.627 and C_P 0.636 are typical of a fast feeder (KCS parent hull, Lackenby shift).",

"The weight balance closes in displacement but not in trim":
"The weight balance closes on displacement but not on trim. At departure the centre of gravity is 5.08 m aft of the centre of buoyancy, because the engine room and the LNG tank are aft and the LCB is at −2 % L, so the ship floats 2.58 m by the stern (T_A 8.06 m, T_F 5.48 m). We accepted this trim in D3 instead of correcting it with ballast, for three reasons. First, the port draught is checked at the deepest point, and T_A 8.06 m is below the 10.0 m limit at every port. Second, the SP07 loading conditions, which carry 1,200–1,590 t of double-bottom ballast for the GM, trim 1.8–2.0 m by the stern with T_A at most 8.16 m. Third, if that ballast went into the forward double-bottom tanks and the fore peak instead, the trim would drop to about 0.8 m (D9 SP07, hand estimate, To be checked), inside the 0.5 % L the course assumes. In a next iteration we would move the LCB aft or the LNG tank forward.",

"The calm-water power grows about as V^3":
"The calm-water power rises roughly with V³ up to 16 kn and faster above that. Wave-making resistance is 3 % of the total at 14 kn, 13 % at 18 kn and 17 % at 20 kn, and between 19 and 20 kn it goes up by about a third (R_W from 94 to 127 kN). The design speed sits just below the steep part of the curve (Fn 0.218 at 18 kn). Contract and trial speeds are 0.53 kn apart because of the 10 % sea margin and the 90 % CSR, and trial to top speed adds 0.6 kn (the last 10 % of the MCR). The operating speed of 15.44 kn is 2.6 kn below the contract speed, so the schedule has a large margin, which we use to cut fuel and carbon (D4, D7).",

"Bow thruster: Papanikolaou (2026) Fig. 5.46":
"For the bow thruster we used Papanikolaou (2026) Fig. 5.46 (jet thruster ratings, after MTI 1987). With L_pp 180.8 m our ship sits on the border between 'container ships up to medium size' (L_pp 50–180 m, F about 0.105–0.165 kN/m²) and 'large container ships' (180–285 m, F about 0.065–0.11 kN/m²). The program's F = 0.10 kN/m² is in the upper part of the large-ship band, just below the medium-ship band, and gives a rate of turn of about 0.4–0.5 °/s at this length, so we kept it. Y0 = F L T = 0.10 × 180.8 × 6.93 = 125 kN; at 0.15 kN/kW that needs 836 kW, i.e. one tunnel thruster of D 1.5 m. The program's propeller is a 4-blade B-series of D 5.55 m with A_E/A_0 = 0.612 from Keller's criterion. The SP02 package's propeller (D 5.54 m, P/D 1.15) needs 0.70 against a Keller minimum of 0.68, so its cavitation margin is small but positive (D9 SP02).",

"The load factors of the consumer groups are Assumed":
"The load factors of the consumer groups are typical values from Klein Woud and Stapersma (2002) (Assumed). The reefers dominate: 300 plugs × 4.4 kW at a load factor of 1.0 in every condition make up 74 % of the sea load. The other groups only matter when manoeuvring, when the bow thruster adds 669 kW. Changing any other factor by 0.2 (apart from the reefers and the thruster) changes the sea load by less than 50 kW, which the shaft generator's margin covers.",

"Watertight bulkheads (x from the AP)":
"Watertight bulkheads (x from the AP): aft peak at 4.0 m, engine-room forward bulkhead at 21.6 m, and hold bulkheads at 47.8, 74.0, 100.2, 126.4 and 152.6 m (one every 26.2 m, with support bulkheads in between). The holds end forward at 165.7 m and the collision bulkhead is at 171.0 m. SOLAS II-1/12 asks for 170.1–175.6 m; the program's L_FP would put the collision bulkhead at 165.7 m, which we list as a weak point (D8). The double bottom is h_DB = B/20 = 1.35 m (SOLAS II-1/9) and the double side is 2.10 m wide along the holds.",

"Tanks (D9 SP07 and DWG-SP07.1):":
"The tanks are shown on DWG-SP07.1 and described in D9 SP07. Water ballast totals 11,119 m³ in 33 pairs of double-bottom, lower-wing and upper-wing tanks beside the holds, plus the aft peak (214 m³), the deep tank and the fore peak. MGO (34 m³) and the back-up fuel oil (157 m³) are in the engine-room wings, and lubricating oil, sludge, bilge and sewage tanks are on the engine-room floor. Fresh water (33 m³) is forward, under the deckhouse. The LNG type C tank (377 m³) sits on deck over the engine room, with its ends B/5 from the side (IGF 5.3.3.1).",

"The round voyage takes 162.0 h:":
"A round voyage takes 162.0 h, which leaves 6 h (3.6 % of the week) for weather worse than the 3 % already added to the distance, a late berth or slow cranes. Half a day lost in port can be made up at about 16.3 kn, but a whole day would need about 18.4 kn, above the contract speed, so the schedule cannot absorb it. Of the 117.5 t of LNG burnt per round voyage, 45.6 % goes on Lisbon – Ponta Delgada, 48.9 % on Praia da Vitória – Lisbon and 5.4 % on the short leg between the islands. In port the gensets burn 18 t of gas oil; shore power from 2030 removes the Lisbon share. Voyage costs (fuel, port dues and cargo handling) are 735 k€ per round voyage, about 427 € per TEU carried, or 83 % of the 515 €/TEU RFR.",

"Stricter scenario (Assumed):":
"We also looked at a stricter scenario (Assumed): the EU ETS price doubles to 181 €/t and the LNG price rises by 50 %, as could happen under tighter climate rules, with the FuelEU steps as now in force. We estimated the effect from the D6 sensitivity runs (each input ±10 %, over which the RFR changes linearly). A ±10 % change in the EUA price moves the RFR by ±1.8 €/TEU, and in the LNG price by ±10.2 €/TEU. The scenario therefore adds about 18 + 51 = 69 €/TEU, taking the RFR to about 584 €/TEU (+13 %). Extrapolating from ±10 % to +100 % is only a first estimate and should be checked with a run of the finance model (To be checked).",

"What drives the RFR:":
"The voyage costs drive the RFR most: port dues and cargo handling make up 53 % of it, while the ship's own costs are only 243 of the 515 €/TEU. Fuel comes next. Of the inputs, the RFR is most sensitive to the gas SFOC (501–530 €/TEU for ±10 %), the open-water efficiency η0 (505–530), the LNG price (505–525) and the crane rate (509–524). The steel price and the labour cost change it by less than 2 €/TEU.",

"k_U = hold TEU / (n_B n_R n_T).":
"k_U = hold TEU / (n_B n_R n_T). For our ship this is 678 / (22 × 9 × 5) = 0.685, while eq. (8) of the course, k_U = 0.5 C_B + 0.4, gives 0.713 at our C_B of 0.627 (0.740 at the assumed 0.68). The D2 ships do not publish their bay, row and tier counts, so we compared them on k_U* = hold TEU × 48.4 m³ per slot / hold box, with the hold box L_cargo (B − 2 w_DH)(D − h_DB). Four D2 ships with a published hold capacity give 0.680–0.808 (mean 0.742); ours gives 0.711 (−4 %). We take the calibrated k_U as 0.685 (range 0.68–0.81). With it, Stage 1 finds 22 bays straight away, whereas eq. (8) gives 20 bays and Stage 2 then adds two. The final ship is the same either way; a k_U that is too high only costs extra iterations. Source: d5/d5_validation.py, d5/d5_output.txt.",

"The objective is the owner's (R14):":
"The objective comes from the owner (R14): the least propulsion power that still keeps one round voyage a week. For a given hull, least power also means least EEDI and least fuel. The least RFR, on the other hand, depends on prices (fuel, carbon, port dues) that will change over 25 years. In practice the two objectives almost agree. The chosen hull has the lowest MCR of the candidates that pass the IS Code, and its RFR is within 0.5 % of that of the least-MCR candidate before the IS check (512.9 €/TEU, 11.88 m deep, which fails the IS Code).",

"Of the inputs, the open-water efficiency":
"The open-water efficiency η0 has the largest effect on the MCR (8,794–10,924 kW for ±10 %), followed by the cargo weight per TEU (9,332–10,414 kW). Fuel consumption, LNG price and crane rate affect the RFR most. Prices change the RFR but not the MCR, so the choice of ship holds whatever the prices. It is sensitive to η0, though: SP02 found 0.577 for a propeller that fits the stern, against 0.589 here, and needs a 10,450 kW engine (D9 SP02). The EEDI margin is the constraint that binds the power; asking for a margin of 4 % or more would cost about 7 % more MCR than our design (table above).",

"The program is drawn in two flowcharts":
"We drew the program as two flowcharts with the ISO 5807 symbols (ISO 1985): terminator, process, decision, data (input and output) and a predefined process for each Stage. Chart 1 is the optimisation in optimize.py. Each of the 640 combinations of design variables is designed with chart 2 and checked against the constraints; the feasible ones are sorted by MCR and checked against IS Code Part A (sp07_d6_is.py) in that order until one passes. Chart 2 is main.design for one candidate: Stage 1 does the container stowage and main dimensions (with h_DB = B/20), Stage 2 the hull and the container count, Stage 3 the weights, deadweight loop and draught, and Stage 4 the loading conditions. The loop repeats until the dimensions settle, and then the candidate is evaluated (voyage, finance, compliance). Source: d6/d6_flowchart.py (Graphviz).",

"The program takes the SFOC (147 g/kWh":
"The program uses a constant SFOC (147 g/kWh in gas mode) and a constant methane slip (1.7 %). In reality a low-pressure dual-fuel two-stroke has its best SFOC and lowest slip near its design load, and both rise as the load drops. At 53 % MCR (propulsion only) the slip would be higher than at 72 % (with the shaft generator), so the shaft generator helps the CII as well as the fuel bill. We still need to check the load curves of the WinGD X62DF-S2.0 in its project guide (To be checked); until then our attained CII is optimistic by the part-load penalty.",

"Rating C needs attained / required":
"A C rating needs attained/required ≤ 1.07 (the d3 boundary for container ships). The ship stays at C until 2032. To keep C it would need 1.8 % lower carbon intensity in 2033, 10 % in 2035 and 30 % in 2040. The possible measures, roughly from cheapest to most expensive, are shore power in port (already planned from 2030), sailing slower where the schedule allows (the margin is only 6 h), hull and propeller cleaning plus an energy-saving device (a few per cent), and finally blending bio-LNG or e-LNG into the fuel once the IMO counts it in the CII (To be checked). Without them the rating drops to D in 2033 and E in 2036, a known weak point of the design.",

"The ballast plan of each condition":
"The ballast plan for each condition, the tank and capacity plan (DWG-SP07.1), the still-water strength and the ballast pumping and treatment system are covered in the D9 SP07 report.",

"The table is at even keel.":
"The table is at even keel. With trim, the stern is the deepest point: T_A is 8.06 m at the design departure (trim 2.58 m) and at most 8.16 m in the SP07 loaded conditions with ballast. That leaves 1.84 m to the binding 10.0 m limit at Praia da Vitória, 2.34 m at Ponta Delgada (10.5 m) and 6.3 m at Lisbon (14.5 m). The limits are those of D1.1: Liscont berth 1 (Yilport) for Lisbon and the Portos dos Açores port notices (Edital 813/2017 and 244/2016) for the Azores, all at chart datum.",

"Freeboard length 184.8 m":
"We took the freeboard length as 184.8 m (1.022 L_PP, Assumed). The tabular freeboard of a type B ship is F_0 = 3,002 mm. The corrections are +151 mm for the block coefficient at 0.85 D (C_B1 0.748 > 0.68), +618 mm for depth (D 14.79 m > L/15 = 12.32 m), −37 mm for the forecastle of 0.07 L and +640 mm because there is no standard sheer. This gives a summer freeboard of 4,374 mm and a deepest allowed draught of 10.43 m. The deep hull pays 618 mm of freeboard for its depth but still keeps 3.50 m of draught in reserve.",

"The deck cargo does not enter the freeboard:":
"Deck cargo does not change the freeboard. The Load Line Convention sets the freeboard from the hull, while the deck stacks are limited by stability (D7.2: 1,250 TEU without ballast) and by visibility (D8). ICLL Reg. 14–16 requires weathertight hatch covers on coamings at least 600 mm high in position 1; ours are 1.60 m.",

"Inside the North-East Atlantic ECA":
"Inside the North-East Atlantic ECA (from 2027) the main engine runs in gas mode, which meets NOx Tier III without after-treatment, and the gensets burn gas oil with 0.10 % sulphur. If the gas supply fails, the engine switches to diesel mode on the ULSFO back-up (0.10 % S). This still meets the sulphur limit, but a low-pressure dual-fuel engine in diesel mode only meets Tier II, so a gas failure inside the ECA would be a NOx non-compliance to report to the flag and port states. Whether an SCR is needed for diesel mode is To be checked. About 400 nm of each round voyage, roughly 23 % of the distance, lies inside the ECA, so the exposure is short.",

"Tank: one IMO type C tank of 377":
"The LNG is carried in one IMO type C tank of 377 m³, athwartships on the open deck over the engine room, with its ends B/5 = 5.42 m from the side. This meets the deterministic location rule of IGF 5.3.3.1 directly; the course layout, with the tank 1.0 m from the side, needed the probabilistic alternative of 5.3.4. The distance to the shell is 5.42 m ≥ 0.80 m (5.3.3.4) and to the bottom 15.79 m ≥ 1.81 m (5.3.3.5), and the probabilistic check also passes with f_CN = 0.0003 < 0.04 (5.3.4). Source: program/d7_igf.py, outputs/program/d7_igf_17_deep_hull.txt.",

"Tank connection space on top of the tank;":
"The tank connection space is on top of the tank, with a bunkering station on each side of the open deck next to it (4.5 × 3.0 m each). The vent mast outlet is 15.21 m above the deck (≥ B/3 = 9.03 m, IGF 6.7.2.7), 6.58 m above the tank connection space (≥ 6 m) and 11.67 m from the engine-room air intakes (≥ 10 m) (D8, DWG-D8.1 sheet 2). The machinery space follows the gas-safe concept, with double-walled gas pipes to the engine (IGF 5.4, 9.6; Assumed). The tank is filled to 95 % at most (IGF 6.8).",
}


def main():
    d = docx.Document(REPORT)
    done = set()
    for p in d.paragraphs:
        t = p.text.strip()
        for start, new in NEW.items():
            if t.startswith(start) and start not in done:
                p.runs[0].text = new
                for r in p.runs[1:]:
                    r.text = ""
                done.add(start)
    missing = [s for s in NEW if s not in done]
    if missing:
        sys.exit("Not found, nothing saved: " + "; ".join(missing))
    d.save(REPORT)
    print(f"{len(done)} paragraphs reworded")


if __name__ == "__main__":
    main()
