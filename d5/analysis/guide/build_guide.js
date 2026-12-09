const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, HeadingLevel, BorderStyle, InternalHyperlink, ExternalHyperlink, Bookmark, CheckBox,
  CommentRangeStart, CommentRangeEnd, CommentReference, FootnoteReferenceRun, Footer, Header, PageNumber,
  LevelFormat, PageBreak, TabStopType,
} = require("docx");

const FONT = "Arial";
const W = 9026;                       // content width, A4 with 1 inch margins
const C = { red: "FBE9E7", redLine: "C0392B", blue: "E8F0FA", blueLine: "2E6DB4", green: "E7F4E4", greenLine: "2E7D32",
            grey: "F2F2F2", greyLine: "8C8C8C", amber: "FFF4D6", amberLine: "B7791F", head: "DCE6F1" };

// ---------- small helpers ----------
const t = (text, o = {}) => new TextRun({ text, font: FONT, ...o });
const b = (text, o = {}) => t(text, { bold: true, ...o });
const P = (children, o = {}) => new Paragraph({ children: typeof children === "string" ? [t(children)] : children, spacing: { after: 120, line: 276 }, ...o });
const link = (anchor, text) => new InternalHyperlink({ anchor, children: [t(text, { style: "Hyperlink" })] });
const xlink = (url, text) => new ExternalHyperlink({ link: url, children: [t(text, { style: "Hyperlink" })] });
const back = () => P([link("map", "Back to the map of the changes")], { spacing: { before: 60, after: 240 } });
const bullet = (children) => new Paragraph({ children: typeof children === "string" ? [t(children)] : children, numbering: { reference: "bullets", level: 0 }, spacing: { after: 60 } });
const num = (children, ref = "nums") => new Paragraph({ children: typeof children === "string" ? [t(children)] : children, numbering: { reference: ref, level: 0 }, spacing: { after: 80 } });
const code = (text) => new Paragraph({ children: [t(text, { font: "Consolas", size: 19 })], shading: { type: ShadingType.CLEAR, fill: "F4F4F4" }, spacing: { after: 40 }, indent: { left: 240 } });
let commentId = 0; const comments = [];
const note = (text, comment) => {                 // a word or number that carries a Word comment
  const id = commentId++;
  comments.push({ id, author: "Group 8", initials: "G8", date: new Date("2026-12-09T00:00:00Z"),
                  children: comment.split("\n").map(s => new Paragraph({ children: [new TextRun({ text: s, font: FONT })] })) });
  return [new CommentRangeStart(id), t(text, { highlight: "yellow" }), new CommentRangeEnd(id), new TextRun({ children: [new CommentReference(id)] })];
};

const border = (color, size = 4) => ({ style: BorderStyle.SINGLE, size, color });
const cell = (children, o = {}) => new TableCell({
  children: (Array.isArray(children) ? children : [children]).map(c => typeof c === "string" ? P(c, { spacing: { after: 40 } }) : c),
  width: { size: o.w, type: WidthType.DXA }, shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } : undefined,
  margins: { top: 70, bottom: 70, left: 110, right: 110 }, columnSpan: o.span,
  borders: o.borders || { top: border("BFBFBF"), bottom: border("BFBFBF"), left: border("BFBFBF"), right: border("BFBFBF") },
});
const table = (head, rows, widths, opt = {}) => new Table({
  width: { size: widths.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: widths,
  rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(P([b(h, { size: 19 })], { spacing: { after: 20 } }), { w: widths[i], fill: C.head })) }),
         ...rows.map((r, k) => new TableRow({ children: r.map((v, i) => {
           const fill = opt.fill ? opt.fill(k, i, v) : undefined;
           const content = typeof v === "string" || typeof v === "number" ? P([t(String(v), { size: 19, bold: opt.boldCol === i })], { spacing: { after: 20 } }) : v;
           return cell(content, { w: widths[i], fill });
         }) }))],
});
// coloured box: a one-cell table with a thick left border
const box = (title, color, line, paras) => new Table({
  width: { size: W, type: WidthType.DXA }, columnWidths: [W],
  rows: [new TableRow({ children: [new TableCell({
    width: { size: W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: color, color: "auto" },
    margins: { top: 100, bottom: 60, left: 180, right: 140 },
    borders: { top: border(color), bottom: border(color), right: border(color), left: border(line, 24) },
    children: [P([b(title, { color: line })], { spacing: { after: 60 } }), ...paras],
  })] })],
});
const gap = () => new Paragraph({ children: [], spacing: { after: 80 } });
const img = (file, wpx, hpx, caption) => [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(require("path").join(__dirname, "..", "out", file)), transformation: { width: wpx, height: hpx },
      altText: { title: caption, description: caption, name: file } })] }),
  P([t(caption, { italics: true, size: 18, color: "555555" })], { alignment: AlignmentType.CENTER, spacing: { after: 200 } }),
];
const H1 = (text, id) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true,
  children: [new Bookmark({ id, children: [t(text)] })] });
const H2 = (text, id) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: id ? [new Bookmark({ id, children: [t(text)] })] : [t(text)] });
const sc = (w, h) => [600, Math.round(600 * h / w)];

// ---------- content ----------
const kids = [];

// cover
kids.push(
  new Paragraph({ spacing: { before: 1600, after: 200 }, children: [t("Azores Express", { size: 56, bold: true, color: "1F3864" })] }),
  new Paragraph({ spacing: { after: 120 }, children: [t("What was corrected in the design and in the validation, and why", { size: 30, color: "2E6DB4" })] }),
  new Paragraph({ spacing: { after: 600 }, children: [t("Guide for the group, 9 December 2026", { size: 22, color: "555555" })] }),
  box("How to use this file", C.blue, C.blueLine, [
    bullet([b("Blue underlined words are links. "), t("Ctrl + click jumps to the section or opens the source page.")]),
    bullet([b("The map on the next page "), t("lists every change with a link to its section. Each section ends with a link back to the map.")]),
    bullet([b("Yellow words carry a comment. "), t("Open Review > Show Comments, or hover over them, to read the short explanation.")]),
    bullet([b("Headings can be folded. "), t("Click the small triangle left of a heading to hide or show its section. The Navigation Pane (View > Navigation Pane) shows all headings.")]),
    bullet([b("The to-do table has tick boxes. "), t("Click a box to tick it and write a name in the Who column.")]),
    bullet([b("Numbers in brackets are footnotes "), t("with the sources.")]),
  ]),
  gap(),
  box("The short version", C.green, C.greenLine, [
    P("Four problems were found and corrected. The double bottom was below the SOLAS minimum, the chosen ship failed the IS Code intact stability criteria, the validation compared quantities that were not defined the same way, and the model had never been checked at the dimensions of real ships."),
    P([t("The corrected ship keeps L_BP 180.8 m and B 27.08 m, is 14.79 m deep instead of 11.33 m, passes the IS Code in every condition and needs "), ...note("0.7 % more freight rate", "515.0 EUR/TEU against 511.2 EUR/TEU before.\nThe extra cost comes from the deeper hull (more GT, more steel up high)."), t(". Against the reference ships, 7 of the 9 compared quantities are now inside the scatter or the range of the data.")]),
  ]),
);

// map
kids.push(
  new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new Bookmark({ id: "map", children: [t("Map of the changes")] })] }),
  P("Each row is one change. The last column jumps to the section that explains it."),
  table(["#", "Change", "In one line", "Status", "Go to"], [
    ["1", "Double bottom height", "0.8 m was below SOLAS. Now B/20 = 1.35 m", "Done", P([link("s_db", "Section 1")])],
    ["2", "Choice of the optimum", "Old ship failed IS Code. Choice repeated with the IS check", "Done", P([link("s_is", "Section 2")])],
    ["3", "Stability, ballast, strength", "Full check of the new ship: all pass", "Done", P([link("s_stab", "Section 3")])],
    ["4", "Validation method", "Six reasons for the big errors, new matching bases", "Done", P([link("s_val", "Section 4")])],
    ["5", "Model check on real ships", "Power +6.9 %, light ship -10.8 % on average", "Done", P([link("s_model", "Section 5")])],
    ["6", "Length and draught", "Still outside, explained, not a model error", "Explained", P([link("s_lt", "Section 6")])],
    ["7", "What is left to do", "Tick boxes, write a name next to each task", "Open", P([link("s_todo", "Section 7")])],
    ["8", "Files that changed", "List of files and how to apply the patch", "Ready", P([link("s_files", "Section 8")])],
  ], [500, 2100, 3626, 1100, 1700], { fill: (k, i, v) => i === 3 ? (v === "Open" ? C.amber : v === "Explained" ? C.blue : C.green) : undefined }),
  gap(),
  H2("Old ship and new ship at a glance"),
  P("Green cells improved, amber cells got a little worse, grey cells did not change."),
  table(["Quantity", "Old design", "Corrected design", "Change"], [
    ["Depth D [m]", "11.33", "14.79", "+3.46"],
    ["Double bottom [m]", "0.80", "1.35", "SOLAS met"],
    ["Tiers in the hold / on deck", "4 / 5", "5 / 3", "cargo lower"],
    ["TEU capacity", "1,611", "1,401", "still above 1,300"],
    ["Design draught [m]", "7.03", "6.93", "-0.10"],
    ["MCR [kW]", "9,623", "9,690", "+0.7 %"],
    ["Required freight rate [EUR/TEU]", "511.2", "515.0", "+0.7 %"],
    ["GT", "14,457", "19,851", "+37 %"],
    ["EEDI margin", "3.3 %", "2.4 %", "smaller"],
    ["IS Code 2.2 and 2.3, loaded", "fail in all 4", "pass in all 4", "fixed"],
    ["Errors inside the reference scatter", "3 of 8", "7 of 9", "fixed"],
  ], [3200, 1900, 1900, 2026], { fill: (k, i, v) => i === 3 ? ({ 0: C.green, 1: C.green, 2: C.green, 3: C.grey, 4: C.grey, 5: C.amber, 6: C.amber, 7: C.amber, 8: C.amber, 9: C.green, 10: C.green }[k]) : undefined }),
);

// 1 double bottom
kids.push(
  H1("1. Double bottom height", "s_db"),
  box("What was wrong", C.red, C.redLine, [
    P("The course program used a fixed double bottom of 0.8 m. SOLAS II-1 Regulation 9.2 asks for at least B/20, not less than 0.76 m and not more than 2.0 m. With B = 27.08 m that is 1.35 m, so the old value was 0.55 m too low. The lecturer sent this correction to all groups on 8 December."),
  ]),
  gap(),
  box("What was done", C.blue, C.blueLine, [
    P([t("The height is now computed in the first stage of the program, right after the number of rows is known: h_DB = B/20, kept between 0.76 m and 2.0 m. For 9 rows this gives "), ...note("1.35 m", "B = 2 x 2.1 (double hull) + 2 x 0.15 + 9 x 2.438 + 8 x 0.08 = 27.08 m\n27.08 / 20 = 1.354 m"), t(". Every one of the 640 candidates gets its own correct value.")]),
  ]),
  gap(),
  box("What changed in the numbers", C.green, C.greenLine, [
    P("The tank top rises 0.55 m, so for the same number of hold tiers the depth grows by 0.55 m and the containers sit higher. The table below shows what the old choice rule gives with the correct double bottom."),
    P([t("The old hull with 5 deck tiers no longer closes (GM -0.41 m). The depth of 11.88 m is the value the lecturer gave for this hull. This ship still fails the IS Code, see "), link("s_is", "Section 2"), t(".")], { spacing: { after: 60 } }),
  ]),
  gap(),
  table(["Quantity", "Old design (0.8 m)", "Same rule, 1.35 m"], [
    ["Depth D [m]", "11.33", "11.88"], ["Tiers hold / deck", "4 / 5", "4 / 4"], ["TEU (hold + deck)", "1,611 (486 + 1,125)", "1,412 (512 + 900)"],
    ["GM at departure [m]", "0.73", "0.50"], ["MCR [kW]", "9,623", "9,610"],
  ], [3226, 2900, 2900]),
  gap(),
  box("Where to look in the files", C.grey, C.greyLine, [
    bullet([t("program/inputs.py: "), b("H_DB_SOLAS = True"), t(" switches the rule on (False gives the course value back)")]),
    bullet([t("program/stage1.py: the height is set right after the rows, before the hold tiers are counted")]),
  ]),
  back(),
);

// 2 IS
const [s1w, s1h] = sc(1700, 918), [g1w, g1h] = sc(1360, 782), [f1w, f1h] = [470, Math.round(470 * 1224 / 1445)];
kids.push(
  H1("2. Choice of the optimum with the intact stability check", "s_is"),
  box("What was wrong", C.red, C.redLine, [
    P([t("The optimisation only checked GM in the loaded condition. The old ship had a freeboard of only 4.3 m on 27 m of breadth, so the deck edge went under water at about 19 deg. After that the righting lever GZ drops fast: it peaked at 20 deg and was "), ...note("negative at 30 deg", "IS Code 2008 Part A 2.2 asks for GZ of at least 0.20 m at 30 deg or more, and for the maximum GZ at 25 deg or more.\nThe old ship had GZ(30) = -0.16 m and its maximum at 20 deg."), t(" in all four loaded conditions. Even with every double-bottom and lower wing tank full, about 3,000 t of ballast up to the freeboard draught, it still failed. So the problem was the shape of the hull, not the loading.")]),
  ]),
  ...img("fig_section.png", s1w, s1h, "Figure 1. Midship sections to scale. The dashed line is the waterline heeled until it reaches the deck edge."),
  ...img("fig_gz.png", g1w, g1h, "Figure 2. GZ curves in the homogeneous condition at departure. The corrected ship keeps a rising GZ past 30 deg."),
  box("What was done", C.blue, C.blueLine, [
    P("The choice rule of the course is kept exactly as it was. One more test is added before a candidate can be chosen: it must pass IS Code 2.2 and 2.3 in the four loaded conditions, with the ballast it needs. Ballast is added in full double-bottom pairs from midship outwards, then in lower wing pairs, until the ship passes or reaches the freeboard draught. Figure 3 shows the steps."),
  ]),
  ...img("fig_flow.png", f1w, f1h, "Figure 3. How the optimum is chosen now. The blue steps are new."),
  box("Result", C.green, C.greenLine, [
    P([t("All 13 candidates with less power than the chosen one have D 11.88 m and 4 deck tiers, and all of them fail, even with 5,300 to 6,000 t of ballast. The two shorter 167.7 m hulls with 5 hold tiers that were tested cannot even reach GM 0.30 m. The first candidate that passes is "), b("x = (s_H 0.50, add_row 0, add_tier 1, n_bunker 1, LCB -2 %)"), t(".")]),
    P([t("For the chosen hull, bunkering every week gives 515.02 EUR/TEU and every second week "), ...note("515.04 EUR/TEU", "The difference is only 0.02 EUR/TEU, so the rule picks weekly bunkering.\nThe smaller tank takes fewer cargo slots and costs less."), t(", so weekly bunkering is kept. The design trim at departure grows to 2.58 m by the stern, which the optimisation still accepts.")], { spacing: { after: 60 } }),
  ]),
  gap(),
  table(["Quantity", "Old design", "Corrected design"], [
    ["L_BP x B x D [m]", "180.8 x 27.08 x 11.33", "180.8 x 27.08 x 14.79"], ["Design draught [m]", "7.03", "6.93"],
    ["Displacement / light ship [t]", "22,265 / 8,745", "21,926 / 8,568"], ["Tiers hold / deck", "4 / 5", "5 / 3"],
    ["TEU (hold + deck)", "1,611 (486 + 1,125)", "1,401 (678 + 723)"], ["MCR [kW]", "9,623", "9,690"],
    ["LNG tank [m3]", "664, bunker every 2nd week", "377, bunker every week"], ["Price [M EUR]", "49.16", "48.01"],
    ["Freight rate [EUR/TEU]", "511.2", "515.0"], ["EEDI margin / CII 2029", "3.3 % / C", "2.4 % / C"],
  ], [3226, 2900, 2900]),
  gap(),
  box("Where to look in the files", C.grey, C.greyLine, [
    bullet([t("sp07/sp07_d6_is.py: runs the choice with the IS check (about 45 minutes). sp07/sp07_d6_is_screen.csv holds the same screening done faster")]),
    bullet([t("program/inputs.py: "), b("D6_IS_X"), t(" holds the answer, and program/optimize.py takes it as the choice (None gives the course rule back)")]),
  ]),
  back(),
);

// 3 stability
kids.push(
  H1("3. Stability, ballast and hull girder of the new ship", "s_stab"),
  P("The full stability chapter was run again on the corrected ship. Everything passes."),
  table(["Condition", "Ballast [t]", "T [m]", "GM [m]", "Deck edge [deg]", "GZ max [m] at [deg]", "GZ 30 deg [m]", "Weather b/a", "Result"], [
    ["Old ship, homogeneous dep.", "0", "6.96", "0.75", "18.7", "0.25 at 20", "-0.16", "0.14", "Fail"],
    ["Homogeneous 1,300 x 10 t, dep.", "1,200", "7.08", "0.93", "31.8", "0.41 at 32", "0.40", "1.40", "Pass"],
    ["Homogeneous 1,300 x 10 t, arr.", "1,200", "7.05", "0.97", "31.9", "0.43 at 33", "0.41", "1.47", "Pass"],
    ["Light containers 1,401 x 9.28 t, dep.", "1,590", "7.17", "0.83", "31.4", "0.38 at 32", "0.37", "1.25", "Pass"],
    ["Light containers 1,401 x 9.28 t, arr.", "1,590", "7.14", "0.87", "31.5", "0.39 at 32", "0.38", "1.30", "Pass"],
    ["Seagoing ballast, dep.", "10,696", "6.22", "6.07", "35.7", "3.31 at 43", "2.76", "3.47", "Pass"],
  ], [2350, 900, 700, 650, 800, 1100, 850, 826, 850], { fill: (k, i, v) => i === 8 ? (v === "Pass" ? C.green : C.red) : undefined }),
  gap(),
  bullet([b("Ballast plan: "), t("every tank full except the upper wing tanks of hold 1 and the fore peak. Aft draught 7.35 m (propeller tips 1.52 m under water), trim 2.25 m (guidance 2.71 m), mean draught 6.22 m (guidance 5.62 m). All criteria and guidance are met. The old plan did not meet the mean draught guidance.")]),
  bullet([b("Hull girder: "), t("the largest still-water bending moment is 939,211 kN m hogging in ballast, "), ...note("90 % of the allowable", "Allowable 1,045,837 kN m from IACS UR S11A and S11.\nLoaded conditions use 57 to 64 %. Shear force never passes 41 %."), t(".")]),
  bullet([b("Hull checks: "), t("all hull integration checks pass. The waterline spacing above the draught was refined to 0.07 m, because the deeper hull made one numerical check miss its 0.2 % tolerance.")]),
  back(),
);

// 4 validation
const [v1w, v1h] = sc(1360, 748);
kids.push(
  H1("4. Validation against the reference ships", "s_val"),
  box("What was wrong: six reasons for the big errors", C.red, C.redLine, [
    num([b("Wrong size basis. "), t("The Appendix A.3 fits were read at our deadweight (13,520 t). Ours is a design deadweight at 10 t/TEU, theirs a summer deadweight at about 14 t/TEU. At our deadweight the fit describes a ship of about 950 TEU, which gave L +27 %, B +17 % and light ship +53 %.")], "why"),
    num([b("Different draughts. "), t("Our design draught (7.0 m) was compared with their summer draught (about 9.5 m). That alone gives -26 %.")], "why"),
    num([b("Deadweight as size. "), t("A container ship is a volume carrier. The -36 % in deadweight only shows 10 t/TEU against 14 t/TEU.")], "why"),
    num([b("Wrong price benchmark. "), t("The price was compared with conventional fuel-oil ships from Chinese yards (25 to 34 M USD). Ours is an LNG dual-fuel ship, so +85 % was expected.")], "why"),
    num([b("Shallow hull. "), t("The 0.8 m double bottom and the missing IS check gave D 11.3 m, against 14 to 15 m on almost every reference ship.")], "why"),
    num([b("No model check. "), t("The model was never run at the dimensions of a real ship, so a model error could not be told apart from a design difference.")], "why"),
  ]),
  gap(),
  box("What was done", C.blue, C.blueLine, [
    bullet([t("Size is measured in TEU. A fit y = a TEU^b is drawn through the reference ships that have each quantity, and our value is compared with the fit at 1,401 TEU.")]),
    bullet([t("Design draught is compared with design draught (6 ships have it). Deadweight and summer draught are no longer compared.")]),
    bullet([t("Light ship is compared per cubic number L_BP x B x D, with 2 reference ships and 3 older ships found for this check"), new FootnoteReferenceRun(1), t(".")]),
    bullet([t("The price is compared with the only published LNG dual-fuel feeder price: CMA CGM, 2,000 TEU, 62.7 M USD in 2021"), new FootnoteReferenceRun(2), t(", scaled to 1,401 TEU by (TEU ratio)^0.6.")]),
    bullet([t("L x B x T is added. It is the size of the underwater box, which carries the displacement.")]),
  ]),
  ...img("fig_validation.png", v1w, v1h, "Figure 4. Error of each quantity against the reference ships. Grey: first validation. Blue: corrected ship on matching bases."),
  table(["Quantity", "Basis", "Ships", "Reference", "Ours", "Error", "Scatter", "Verdict"], [
    ["L_BP [m]", "TEU fit", "12", "153.2", "180.8", "+18.0 %", "3.3 %", "outside"],
    ["B [m]", "TEU fit", "13", "26.71", "27.08", "+1.4 %", "3.1 %", "inside"],
    ["D [m]", "TEU fit", "12", "13.61", "14.79", "+8.6 %", "8.9 %", "inside"],
    ["Design draught [m]", "TEU fit", "6", "8.43", "6.93", "-17.7 %", "3.5 %", "outside"],
    ["L B T [m3]", "TEU fit", "6", "34,526", "33,951", "-1.7 %", "6.8 %", "inside"],
    ["Light ship / L B D [t/m3]", "mean", "5", "0.137", "0.118", "-13.9 %", "15.4 %", "inside"],
    ["MCR at 18 kn [kW]", "TEU fit, V^3", "6", "9,029", "9,690", "+7.3 %", "11.9 %", "inside"],
    ["Gensets per reefer [kWe]", "mean", "4", "11.5", "12.0", "+4.0 %", "10.5-13.1", "inside"],
    ["Price [M USD]", "LNG benchmark", "1", "50.6", "52.8", "+4.2 %", "one value", "within 10 %"],
  ], [1900, 1300, 650, 1000, 900, 900, 1000, 1376], { fill: (k, i, v) => i === 7 ? (v === "outside" ? C.red : C.green) : undefined }),
  P([t("The two outside rows are explained in "), link("s_lt", "Section 6"), t(".")], { spacing: { before: 100 } }),
  back(),
);

// 5 model check
kids.push(
  H1("5. Model check at the dimensions of real ships", "s_model"),
  P("The methods of the program were run at the main dimensions, draught and speed of each reference ship, and the result was compared with what the ship really has. This shows the error of the model alone, without the effect of our design choices."),
  table(["Ship", "Power ship / model [kW]", "Error", "Light ship ship / model [t]", "Error"], [
    ["Containerships Nord (LNG)", "10,080 / 11,290", "+12.0 %", "9,066 / 7,127", "-21.4 %"],
    ["Tropic Hope", "14,280 / 12,676", "-11.2 %", "7,220 / 6,056", "-16.1 %"],
    ["Sabre Trader", "10,035 / 10,508", "+4.7 %", "", ""],
    ["KMTC Tokyo (power at 78 % MCR)", "10,764 / 13,956", "+29.7 %", "", ""],
    ["Seaboard Legend", "8,200 / 8,185", "-0.2 %", "", ""],
    ["San Vicente Express", "13,560 / 14,424", "+6.4 %", "", ""],
    ["Vera Rambow", "", "", "7,155 / 6,618", "-7.5 %"],
    ["Elbblue", "", "", "4,935 / 5,121", "+3.8 %"],
    ["Raquel S", "", "", "8,099 / 7,069", "-12.7 %"],
    ["Mean", "", "+6.9 %", "", "-10.8 %"],
  ], [2626, 2000, 1100, 2200, 1100], { boldCol: undefined, fill: (k) => k === 9 ? C.head : undefined }),
  gap(),
  bullet([b("Power: "), t("mean absolute error 10.7 %, the normal accuracy of Holtrop and Mennen. No correction is needed.")]),
  bullet([b("Light ship: "), t("the model is about 11 % light. A factor of 1.12 was tested. It moves the draught to 7.91 m, but the ship then needs about 2,300 t of permanent ballast and 8 % more power. Three of the five light ships come from one source only, so the factor is "), ...note("kept as a sensitivity", "program/inputs.py: LS_CALIB = 1.0 (not applied).\nSet it to 1.12 to see the effect.\nA class or yard light ship would settle this."), t(" and not applied.")]),
  back(),
);

// 6 L and T
kids.push(
  H1("6. Why length and draught are still outside", "s_lt"),
  P([t("Length +18 % and draught -18 % are the same thing seen twice. The product "), b("L x B x T is only 1.7 % below the reference fit"), t(", so the ship has the same underwater volume as the reference ships, spread over a longer and shallower hull. Three reasons make the hull long:")]),
  num([b("Least power. "), t("A longer hull runs at a lower Froude number (0.22 against 0.24 for a 153 m ship at 18 kn), so it needs less power for the same displacement.")], "lt"),
  num([b("Stability. "), t("With 9 rows, the 167.7 m hulls with 5 hold tiers that were tested cannot reach GM 0.30 m at 1,300 TEU x 10 t. 180.8 m is the shortest hull that meets GM and the IS Code.")], "lt"),
  num([b("Validity of the resistance method. "), t("Holtrop and Mennen are valid for container ships with L/B of at least 6.0. At B 27.08 m that excludes hulls shorter than 162.5 m. The reference ships sit at L/B 5.8 to 6.1 (Containerships Nord 5.98, ours 6.68).")], "lt"),
  P("This is a design difference that can be defended, not a model error. It should be written this way in the validation chapter.", { spacing: { before: 100 } }),
  back(),
);

// 7 to do
const todo = [
  "Run the whole design program again so the datasheet, report tables and figures use the corrected ship",
  "Run the propulsion matching again (MCR 9,690 kW, design draught 6.93 m) and check the engine choice",
  "Update the power and propulsion chapter and the voyage and finance spreadsheet",
  "Replace the validation chapter of the group report with the method and table of Section 4",
  "Draw the general arrangement, hull form and 3D model on the corrected hull",
  "Find a class or yard source for the light ship of a reference ship",
];
kids.push(
  H1("7. What is left to do", "s_todo"),
  P("Click a box to tick it and write who takes each task."),
  table(["Done", "Task", "Who"], todo.map(s => [P([new CheckBox({ checked: false })], { alignment: AlignmentType.CENTER }), s, ""]), [800, 6426, 1800]),
  back(),
);

// 8 files
kids.push(
  H1("8. Files that changed and how to apply them", "s_files"),
  P([t("All changes come as one patch file (G8_all_changes.patch, two commits) on top of the current repository, and also as a zip with the same files. To apply it from the repository folder (--keep-cr is needed because some CSV files use Windows line ends):")]),
  code("git am --keep-cr G8_all_changes.patch"),
  code("python program/report.py              (about 16 min, whole design on the new ship)"),
  code("cd sp07 && python sp07_stability.py   (about 5 min, stability chapter)"),
  code("cd d5 && python d5_validation_matched.py   (about 1 min, validation)"),
  gap(),
  table(["File", "What changed"], [
    ["program/inputs.py", "H_DB_SOLAS (double bottom B/20), D6_IS_X (the corrected choice), LS_CALIB = 1.0 (sensitivity only)"],
    ["program/stage1.py", "double bottom height from the rows"],
    ["program/stage3.py", "light ship factor hook (left at 1.0)"],
    ["program/optimize.py", "takes D6_IS_X as the choice when it is feasible"],
    ["program/review.py, d7_igf.py", "use the new ship"],
    ["program/GROUP8_CHANGES.txt", "change 19 with all numbers"],
    ["sp07/sp07_d6_is.py (new)", "choice of the optimum with the IS check"],
    ["sp07/sp07_conditions.py", "loaded conditions take the ballast the IS Code needs, LOW 1 filled in seagoing ballast"],
    ["sp07/sp07_hull.py", "waterlines refined to 0.07 m above the draught"],
    ["sp07/ other files", "new ship and new outputs"],
    ["sp02/sp02_propulsion.py", "new ship (must be run again)"],
    ["d5/d5_validation_matched.py (new)", "validation on matching bases"],
    ["d5/d5_extra_refs.csv (new)", "light ships and prices found for the check, with sources"],
    ["d5/analysis/ (new)", "the scripts behind every number of this guide, see its README"],
  ], [3300, 5726]),
  back(),
);

// glossary
kids.push(
  H1("Glossary", "glossary"),
  table(["Term", "Meaning"], [
    ["GM", "Metacentric height. Initial stability at small heel angles."],
    ["GZ", "Righting lever. The arm that brings the ship back upright at a given heel angle."],
    ["IS Code 2.2", "Areas under the GZ curve, GZ of at least 0.20 m at 30 deg or more, maximum GZ at 25 deg or more, GM of at least 0.15 m."],
    ["IS Code 2.3", "Weather criterion. The ship must resist a steady beam wind and a gust while rolling (area b must be larger than area a)."],
    ["Deck edge angle", "Heel angle at which the deck edge reaches the water. After it the waterplane shrinks and GZ falls."],
    ["MCR", "Maximum continuous rating of the main engine."],
    ["Freight rate (RFR)", "Freight per TEU that pays back the ship over its life (net present value zero)."],
    ["s_H, add_row, add_tier", "Design variables: share of TEU in the hold, extra row, extra hold tier."],
    ["n_bunker", "Number of round voyages between LNG bunkerings."],
    ["TEU fit", "Power law y = a TEU^b through the reference ships. The scatter is how far real ships sit from it."],
  ], [2400, 6626]),
  back(),
);

const doc = new Document({
  creator: "Group 8", title: "Azores Express, corrections to the design and the validation",
  comments: { children: comments },
  footnotes: {
    1: { children: [P([t("Light ships of Vera Rambow, Elbblue and Raquel S from the ship database at "), xlink("https://ships.jobmarineman.com/vera-rambow-9432220/", "ships.jobmarineman.com"), t(" (single source).")])] },
    2: { children: [P([t("CMA CGM 2,000 TEU LNG feeders, 627 M USD for ten ships, "), xlink("https://lngprime.com/europe/cma-cgm-takes-delivery-of-new-lng-powered-feeder-vessel/115095/", "LNG Prime"), t(".")])] },
  },
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true, color: "1F3864" }, paragraph: { spacing: { before: 120, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 26, bold: true, color: "2E6DB4" }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] },
    ...["nums", "why", "lt"].map(r => ({ reference: r, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] })),
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1300, left: 1440, right: 1440 } } },
    headers: { default: new Header({ children: [P([t("Azores Express, corrections to the design and the validation", { size: 16, color: "888888" })], { alignment: AlignmentType.RIGHT })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [t("Page ", { size: 16, color: "888888" }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: "888888" }), t("   |   ", { size: 16, color: "888888" }), new InternalHyperlink({ anchor: "map", children: [t("Map of the changes", { size: 16, style: "Hyperlink" })] })] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(require("path").join(__dirname, "..", "out", "G8_Corrections_Guide.docx"), buf); console.log("written"); });
