# LTC4364-2 surge stopper — 12 V pass, 92 V for 150 ms

Closed-form operating point, ngspice check, worst case, Monte Carlo, temperature, sensitivity, derating, supply budget, time domain, and faults for the surge stopper drawn in `LTSpice/LTC4364-2_nominal.asc`. The same BOM is a KiCad board. KiTherm solves Q1 and Q2 at the 12 V conduction loss only.

The 92 V interval on this BOM is an overcurrent event. At 12 V the 4 Ω load draws about 2.91 A and stays under the current-limit trip, so both FETs stay fully on. The FB divider wants about 26.8 V. A 4 Ω load at that voltage wants about 6.7 A, and the typical current limit is 50 mV / 10 mΩ = 5 A, so OUT sits near 20 V until the timer turns HGATE off. The datasheet front-page plot is a 0.5 A load. That comparison is in the notebooks and is not the shipped load.

## Operating point (shipped defaults)

| Item | Value |
|------|--------|
| 12 V, 4 Ω | Pass-through. 2.91 A, VOUT 11.65 V, Q1 about 0.65 W at typical RDS(on) |
| 92 V, 4 Ω | Current limit. 5.00 A, VOUT 20.0 V, Q1 about 359 W, fault at 54 ms |
| 92 V, 0.5 A | Voltage clamp. VOUT 26.8 V, Q1 about 33 W, timer 437 ms, gate stays up through the 150 ms pulse |
| Sense | R3 = 10 mΩ. The 12 V drop is under the 45 mV minimum trip |
| FETs | Q1 FDB33N25 (datasheet M1), Q2 FDB3682 (datasheet M2) |
| Power path | VIN → Q1 drain → Q1 source → Q2 source → Q2 drain → R3 → OUT |
| VCC | R9 2.2 kΩ from VIN, D1 1N5373B. Clamped near 68 V during the surge |
| Timer | C2 6.8 µF. Fault current uses VCC − VOUT |

`Rload` is an external test load. It is not a board resistor.

## What you edit

The first code cell of each notebook is the circuit. Change a value and re-run that notebook from the top. Worst case, Monte Carlo, ngspice, the generated LTspice decks, and the KiTherm powers all read that cell. Tolerances are fractions (`0.01` = 1%).

Shipped defaults live in `surge_stopper_design/params.py`. `python _build_notebooks.py` rewrites the notebook cells back to those defaults.

Stated because the drawing does not give them: 1% on R1, R2, R5, R6, R10, and R3; ±20% on C2; R9 is an assumed 1206 0.25 W part; the derate fraction is 0.50; the Q2 forward-drop budget is 0.25 V. IC limits come from LTC4364 Rev. B. A limit that already spans temperature is not given a second tempco.

## Notebooks

| Notebook | Content |
|----------|---------|
| 01 | Analytical operating point at 12 V and 92 V, both loads |
| 02 | ngspice behavioral sources against the closed form |
| 03 | Worst case on the FB, sense, UV/OV, and timer boxes |
| 04 | Uniform Monte Carlo, seed 42 |
| 05 | LTspice: 1 nominal, 8 worst-case corners, 20 Monte Carlo. Flags on in this notebook only |
| 06 | −40 °C to 125 °C. Resistor and RDS tempco only; the IC boxes already include temperature |
| 07 | Tornado on R5, R6, R3, R1, R2, R10, and C2 |
| 08 | Derating and Q1 P²t. A missing SOA number is a GAP |
| 09 | Supply budget at 12 V and 92 V, both loads |
| 10 | Piecewise waveform with the nominal LTspice V(OUT) overlaid |
| 11 | Shorts, hold-up, reverse input, and the −2 retry |
| 12 | KiCad board, one copper layer at a time |
| 13 | Backplane placement and routing, from the saved board steps |
| 14 | KiTherm, Q1 and Q2, 12 V conduction loss only |
| 15 | BetterSPICE of the imported hand-drawn sheet |

Notebook 05 turns on `RUN_LTSPICE_NOM`, `RUN_LTSPICE_WC`, and `RUN_LTSPICE_MC`. `N_LTSPICE_MC` is 20 there and 10 in the other notebooks, which leave the three flags off. The worst-case decks are FB high, FB low, R3 high, R3 low, C2 min, C2 max, the UV divider at its rising maximum, and the OV divider at its rising minimum. The macromodel keeps its own FB and sense boxes. A finished raw whose deck digest matches is reused unless `FORCE_RERUN` is set.

`LTSpice/LTC4364-2_nominal.asc` is the hand-drawn reference and is left as drawn. Generated decks are copies. `LTC4364-2.sub` is copied beside a deck at run time and is not stored in this tree.

## Verdict

The verdict is a screen of the closed forms against the ratings on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.

Scored checks that do not pass on the shipped BOM:

- R9 at 92 V dissipates 0.34 W against the 0.125 W derated limit of the assumed 0.25 W package. FAIL. The rating is not raised to hide it.
- The 4 Ω fault time is 54 ms. HGATE turns off before the 150 ms pulse ends. FAIL. The 0.5 A comparison rides through.
- Q1 P²t has no FDB33N25 SOA number on file. GAP, not a pass. Voltage rating is not the binding screen: 92 V is under 80% of 250 V.

The 12 V KiTherm junction estimates pass. They are the continuous operating point, not a surge-survival check.

## KiCad

`kicad/` is the same circuit. References match the LTspice drawing. C4 is the 22 µF output capacitor. J2 is the external-load connector. R4 is the 10 Ω resistor between HGATE and the Q1 gate. U1 is an MSOP-16 with no exposed pad (`Package_SO:MSOP-16_3x4.039mm_P0.5mm`). Q1 and Q2 are `Package_TO_SOT_SMD:TO-263-2`.

The board is 70 mm × 50 mm and 1.6 mm, on four layers. F.Cu and B.Cu carry the parts and the signals. In1.Cu is a solid ground plane. In2.Cu has no pour. `make_board.py` regenerates the layout under KiCad's Python. The board file has no stack-up. Copper weight is set in the KiTherm project: 70 µm on all four copper layers, with the dielectrics at 0.44 mm so the stack stays 1.6 mm.

`kicad/drc.rpt` has 0 violations and 0 unconnected items. `kicad/erc.rpt` has 0 violations.

## KiTherm

Steady state, still air, 25 °C, emissivity 0.9, 16.09 W/m²K on the top and the edges, 8.05 W/m²K on the bottom. Heat sources are the 12 V I²RDS(on) losses at maximum RDS(on), from `thermal.conduction_12v`: Q1 0.790 W, Q2 0.302 W. Surge power is not a heat source. A steady-state solve at the 92 V loss would describe a board that has been hot for minutes.

| | Q1 package | Q2 package | Q1 tab | Q2 tab |
|--|--|--|--|--|
| Baseline (415k tets) | 41.37 °C | 42.27 °C | 40.93 °C | 42.17 °C |
| Fine mesh (1.05M tets) | 41.47 °C | 42.39 °C | 41.04 °C | 42.28 °C |

The fine mesh moved the package peaks by 0.11 K and 0.12 K. Energy error is under 0.001%.

The junction estimate is ours, not a KiTherm output: tab temperature plus datasheet RθJC times the same 12 V power. Q1 is 41.4 °C against 150 °C (0.53 °C/W). Q2 is 42.6 °C against 175 °C (1.58 °C/W). The tab is the largest lead-frame solid in the TO-263-2 STEP model.

Projects: `thermal/surge_stopper.thermal.json` and `thermal/surge_stopper_fine.thermal.json`. `thermal/setup_project.py` writes the powers, the STEP body roles, the 70 µm copper, and the still-air boundaries. Notebook 12 reads `results/kitherm/baseline_results.json`, `fine_results.json`, and `baseline_tabs.json`. Temperature maps are `results/figures/12_kitherm_baseline_top.png` and `12_kitherm_baseline_bottom.png`, with the fine pair beside them.

```bash
kitherm run thermal/surge_stopper.thermal.json --case baseline
kitherm run thermal/surge_stopper_fine.thermal.json --case fine
kitherm report-pdf thermal/surge_stopper.thermal.json --case baseline
kitherm clean thermal/surge_stopper.thermal.json
```

`thermal/thermal_sim/` is gitignored. `kitherm clean` drops the rebuildable mesh files and keeps `results.json`.

## Setup

```bash
pip install -r requirements.txt
python -m pytest test_design.py test_reproducibility.py
python _validate_notebooks.py
```

`python -m pytest` does not launch LTspice, KiCad, ngspice, KiTherm, or BetterSPICE. `python _validate_notebooks.py` does: notebook 02 runs ngspice, notebook 05 runs LTspice (nominal, eight corners, 20 Monte Carlo), notebook 01 exports the KiCad schematic, notebook 12 renders the board and runs `kitherm report`, and notebook 13 runs `bspice` on a behavioral circuit and embeds the animation. `find_ltspice` honors `LTSPICE_EXE`. `find_bspice` honors `BSPICE`. The desktop `betterspice` launcher is not the batch engine.
