"""Generate notebooks 01–12. The BOM cell in each notebook is the circuit."""

from __future__ import annotations

import json
import math
import uuid
from pathlib import Path

from surge_stopper_design.params import CircuitParams

ROOT = Path(__file__).resolve().parent
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)


def _lines(source: str) -> list[str]:
    source = source.strip("\n")
    if not source:
        return []
    parts = source.split("\n")
    return [line + "\n" for line in parts[:-1]] + [parts[-1]]


def md(source: str) -> dict:
    return {"cell_type": "markdown", "id": uuid.uuid4().hex[:12], "metadata": {}, "source": _lines(source)}


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "id": uuid.uuid4().hex[:12],
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": _lines(source),
    }


def notebook(cells: list[dict]) -> dict:
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "cells": cells,
    }


def write_nb(name: str, cells: list[dict]) -> None:
    path = NB_DIR / name
    path.write_text(json.dumps(notebook(cells), indent=1), encoding="utf-8")
    print("wrote", path.name)


def _lit(value: object) -> str:
    if value is None:
        return "None"
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, str):
        return repr(value)
    x = float(value)
    ax = abs(x)
    if ax == 0:
        return "0.0"
    if 1e-3 <= ax <= 1000:
        return f"{x:.8g}"
    exp = int(math.floor(math.log10(ax) / 3.0) * 3)
    return f"{x / 10**exp:.8g}e{exp}"


def boot_source(ltspice: bool = False) -> str:
    p = CircuitParams()
    knobs = [
        ("R1", "r1", "ohm, VIN to the UV pin"),
        ("R10", "r10", "ohm, UV pin to the OV pin"),
        ("R2", "r2", "ohm, OV pin to GND"),
        ("R_DIV_TOL", "r_div_tol", "fraction on R1, R10, and R2"),
        ("R5", "r5", "ohm, OUT to FB"),
        ("R6", "r6", "ohm, FB to GND"),
        ("R_FB_TOL", "r_fb_tol", "fraction on R5 and R6"),
        ("R3", "r_sns", "ohm, sense resistor"),
        ("R3_TOL", "r_sns_tol", "fraction"),
        ("R3_PWR", "r_sns_pwr", "watt rating, planned 2512"),
        ("R3_TC", "r_sns_tempco", "1/°C"),
        ("R9", "r9", "ohm, VIN to VCC"),
        ("R9_PWR", "r9_pwr", "watt. The drawing does not state a package; 0.25 W is assumed"),
        ("R4", "r4", "ohm, series between HGATE and the Q1 gate"),
        ("R7", "r7", "ohm, ENOUT pull-up to OUT"),
        ("R8", "r8", "ohm, FLT pull-up to OUT"),
        ("C2", "c_tmr", "F, TMR"),
        ("C2_TOL", "c_tmr_tol", "fraction"),
        ("C1", "c_hgate", "F, HGATE to GND"),
        ("C3", "c_vcc", "F, VCC to GND"),
        ("CLOAD", "c_load", "F, OUT to GND"),
        ("CLOAD_ESR", "c_load_esr", "ohm"),
        ("RLOAD", "r_load", "ohm. External test load, not a board resistor"),
        ("I_COMPARE", "i_compare", "A. Datasheet front-page load, not the 4 ohm BOM"),
        ("VZ", "vz", "V, D1"),
        ("VZ_TOL", "vz_tol", "fraction"),
        ("VZ_PWR", "vz_pwr", "watt"),
        ("VIN", "vin_nom", "V"),
        ("VSURGE", "vin_surge", "V"),
        ("T_SURGE0", "surge_start", "s"),
        ("T_SURGE1", "surge_end", "s"),
        ("RDS_Q1", "rds_q1", "ohm, FDB33N25 typical at 10 V, 25 °C"),
        ("RDS_Q1_MAX", "rds_q1_max", "ohm"),
        ("VDS_Q1", "vds_q1", "V"),
        ("RDS_Q2", "rds_q2", "ohm, FDB3682 typical at 10 V, 25 °C"),
        ("RDS_Q2_MAX", "rds_q2_max", "ohm"),
        ("RDS_Q2_HOT", "rds_q2_hot", "ohm typical at 175 °C"),
        ("VDS_Q2", "vds_q2", "V"),
        ("VFW_BUDGET", "vfw_budget", "V, Q2 drop budget at the 12 V current"),
        ("DERATE", "derate_frac", "fraction of the resistor or zener rating"),
        ("TAMB", "t_amb", "°C"),
        ("SOA_P2T", "soa_p2t_limit", "W²s. None until a datasheet SOA point is entered"),
    ]
    lines = [
        "%matplotlib inline",
        "from pathlib import Path",
        "import json",
        "import sys",
        "import numpy as np",
        "import pandas as pd",
        "import matplotlib.pyplot as plt",
        "try:",
        "    from IPython.display import display",
        "except Exception:",
        "    def display(obj):",
        "        print(obj)",
        "",
        "ROOT = Path.cwd().resolve()",
        "if ROOT.name == 'notebooks':",
        "    ROOT = ROOT.parent",
        "if str(ROOT) not in sys.path:",
        "    sys.path.insert(0, str(ROOT))",
        "",
        "from surge_stopper_design.params import CircuitParams, CHIP",
        "from surge_stopper_design import analysis, plots, schematic, reporting, provenance",
        "",
        "# --- EDITABLE BOM -------------------------------------------------------",
        "# This cell is the circuit for this notebook. Analytical, ngspice,",
        "# worst case, Monte Carlo, and the generated LTspice decks follow `p`.",
        "# Tolerances are fractions (0.01 = 1%).",
    ]
    for name, field, comment in knobs:
        suffix = f"  # {comment}" if comment else ""
        lines.append(f"{name} = {_lit(getattr(p, field))}{suffix}")
    lines += [
        "",
        "SEED = 42",
        "FORCE_RERUN = False",
        "N_MC = 500",
        f"N_LTSPICE_MC = {20 if ltspice else 10}",
        f"RUN_LTSPICE_NOM = {ltspice}",
        f"RUN_LTSPICE_WC = {ltspice}",
        f"RUN_LTSPICE_MC = {ltspice}",
        "",
        "p = CircuitParams(",
    ]
    for name, field, _comment in knobs:
        lines.append(f"    {field}={name},")
    lines += [
        ")",
        "",
        "FIG = ROOT / 'results' / 'figures'",
        "FIG.mkdir(parents=True, exist_ok=True)",
        "print('ROOT =', ROOT)",
        "print(analysis.headline(p))",
        "print('LTspice flags nom/wc/mc =', RUN_LTSPICE_NOM, RUN_LTSPICE_WC, RUN_LTSPICE_MC)",
    ]
    return "\n".join(lines)


def verdict_cell(notebook_name: str) -> dict:
    return code(
        f"""NOTEBOOK = {notebook_name!r}
tabs = ROOT / 'results' / 'kitherm' / 'baseline_tabs.json'
kitherm = json.loads(tabs.read_text()) if tabs.exists() else None
if kitherm is None:
    print('KiTherm junction check: NOT RUN (no results/kitherm/baseline_tabs.json)')
checks = reporting.design_checks(p, kitherm)
print(reporting.verdict_text(p, checks))
display(checks)
provenance.record_notebook_run(
    p,
    {{'notebook': NOTEBOOK, 'seed': SEED, 'force_rerun': FORCE_RERUN}},
)
"""
    )


READ = (
    "Read the verdict as a screen of the closed forms against the ratings on the BOM. "
    "A PASS is not loop stability, a Kelvin-layout proof, or a hardware qualification. "
    "FAIL and GAP stay visible. The 92 V, 4 Ω row is an overcurrent event on this BOM. "
    "The 0.5 A row is the datasheet front-page comparison."
)


def nb01() -> list[dict]:
    return [
        md(
            """# 01 — Analytical operating point

The drawing is the LTC4364 front-page application with two edits: R3 is 10 mΩ and the test load is 4 Ω. At 12 V that load wants about 3 A. The sense voltage is about 30 mV, under the 45 mV minimum trip, so both FETs stay enhanced. Pass-through.

At 92 V the FB divider wants about 26.8 V. A 4 Ω load at 26.8 V would draw about 6.7 A. The typical current limit is 50 mV / 10 mΩ = 5 A, so the output collapses to 20 V and the overcurrent timer runs. The datasheet front-page plot is the other load, 0.5 A, and that one is a voltage clamp.

Q1 drain is on VIN. Q1 source and Q2 source are tied together. Q2 drain feeds R3, and OUT is the load side of R3. R4 is the 10 Ω resistor in series with HGATE, not a DGATE resistor. DGATE ties straight to the Q2 gate. SHDN ties to VCC.

The figure is a PDF export of `kicad/surge_stopper.kicad_sch`. It is the KiCad schematic.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md(
            """## Results

### Three operating points

`which` on `solve` selects the IC box only. Resistor corners are a separate `CircuitParams`. `worst_rds` is explicit and is off in this table, so the 12 V drop uses typical RDS(on). The figure under the table is the KiCad schematic export."""
        ),
        code(
            """from surge_stopper_design import artifacts
table = analysis.operating_table(p)
cols = ['case', 'mode', 'vout', 'i_load', 'vsense', 'vds_q1', 'p_q1', 'vcc', 'dv_timer', 't_fault', 't_on', 'gate_stays_up', 'p2t']
display(table[cols])
fab = artifacts.kicad_schematic(FIG / '01_kicad_schematic.png', force=FORCE_RERUN)
plots.show(fab)
print('KiCad schematic export of kicad/surge_stopper.kicad_sch')
print('Q2 drop at the 12 V current, RDS max:', round(analysis.forward_drop(p), 4), 'V')
print('UV falling / OV rising, typical:', round(analysis.uv_falling(p), 4), round(analysis.ov_rising(p), 4))
print('VREG typ / min / max:', analysis.v_reg_bounds(p))
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("01_analytical_operating_point.ipynb"),
    ]


def nb02() -> list[dict]:
    return [
        md(
            """# 08 — ngspice cross-check

ngspice does not run the LTC4364 macromodel. The deck drives OUT at the analytical clamp, lets the FB divider produce the servo voltage, and charges CTMR with the closed-form timer current. Agreement here means the arithmetic and the deck agree. It is not a transistor-level check.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.simulate import run_check, load_wave
hot = analysis.surge(p)
got = run_check(p, ROOT / 'results' / 'ngspice_check', force=FORCE_RERUN)
expect = {
    'fb': analysis.fb_v('typ'),
    'uv': p.vin_nom * (p.r10 + p.r2) / (p.r1 + p.r10 + p.r2),
    'ov': p.vin_nom * p.r2 / (p.r1 + p.r10 + p.r2),
    't_cross': hot.t_fault,
}
rows = []
for key, pred in expect.items():
    rows.append({'node': key, 'ngspice': got[key], 'analytical': pred, 'delta': got[key] - pred})
frame = pd.DataFrame(rows)
display(frame)
wave = load_wave(ROOT / 'results' / 'ngspice_check')
plots.show(plots.plot_ngspice(wave, FIG / '02_ngspice.png', got['t_cross'], expect['fb']))
provenance.save_result(frame, ROOT / 'results' / 'ngspice_vs_analytical.csv', p, {'notebook': '08_ngspice_vs_analytical.ipynb', 'seed': SEED})
print(provenance.result_status(ROOT / 'results' / 'ngspice_vs_analytical.csv', p, {'notebook': '08_ngspice_vs_analytical.ipynb', 'seed': SEED}))
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("08_ngspice_vs_analytical.ipynb"),
    ]


def nb03() -> list[dict]:
    return [
        md(
            """# 04 — Grouped corners

Each row moves one group. The FB row stacks the servo box with R5 and R6. The sense row stacks the 45/55 mV box with R3. The timer row stacks capacitor tolerance with the min or max timer current. The divider row reports the UV maximum and the OV minimum. These are not a single stacked corner of every part at once.

The RSS column on VREG is a statistical estimate, not a guaranteed bound. The IC boxes already span temperature, so this notebook does not add another tempco on top of them.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.worst_case import grouped_corners, rss_vreg
corners = grouped_corners(p)
display(corners)
plots.show(plots.plot_corners(corners, FIG / '03_corners.png'))
print('VREG RSS (statistical, not a bound):', rss_vreg(p))
t = p.r_div_tol
uv_rise_max = (CHIP.vuv_max + CHIP.vuv_hyst_max) * (p.r1 * (1 + t) + (p.r10 + p.r2) * (1 - t)) / ((p.r10 + p.r2) * (1 - t))
print('UV rising maximum, divider tolerance stacked on the max rising threshold:', round(uv_rise_max, 3), 'V')
provenance.save_result(corners, ROOT / 'results' / 'worst_case.csv', p, {'notebook': '04_worst_case.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("04_worst_case.ipynb"),
    ]


def nb04() -> list[dict]:
    return [
        md(
            """# 03 — Monte Carlo

Independent uniform draws on R5, R6, R3, R1, R10, R2, C2, and the 45–55 mV sense box. `SEED` fixes the sequence. The histograms describe this sample. They are not a yield and not a guarantee.

The surge mode and the fault time in the sample use the typical sense box inside `solve`. The `ilim` column is the drawn sense voltage over the drawn R3, reported beside that solve rather than inside it.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.monte_carlo import sample_metrics
mc = sample_metrics(p, n=N_MC, seed=SEED)
display(mc.samples.describe())
ride = float(mc.samples.gate_up_92.mean())
print('share of 4 Ω draws that ride through 150 ms:', ride)
print('mode counts:', mc.samples.mode_92.value_counts().to_dict())
plots.show(plots.plot_mc(
    mc.samples, 'vreg', FIG / '04_mc_vreg.png',
    'VREG (V)', 'Analytical Monte Carlo, VREG',
))
plots.show(plots.plot_mc(
    mc.samples, 't_fault_92', FIG / '04_mc_tfault.png',
    '92 V, 4 Ω fault time (s)',
    f'Analytical Monte Carlo, fault time. Ride-through share {ride:.0%}.',
    reference=0.150, reference_label='150 ms pulse',
))
provenance.save_result(mc.samples, ROOT / 'results' / 'mc_analytical.csv', p, {'notebook': '03_monte_carlo.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("03_monte_carlo.ipynb"),
    ]


def nb05() -> list[dict]:
    return [
        md(
            """# 02 — LTspice

This notebook reads the nominal deck, eight worst-case decks, and 20 Monte Carlo decks already solved under Wine. It does not rewrite those decks. A rewrite from the current hand-drawn sheet would change the digest and launch the batch again. The reference PWL holds 12 V, steps to 92 V, then ramps back to 12 V over the next 250 ms. The analytical pulse is a rectangle from 100 ms to 250 ms. The hand-drawn `LTSpice/LTC4364-2_nominal.asc` is not modified. `LTC4364-2.sub` is copied beside a generated deck at run time and is not part of the source tree.

The eight corners move resistors and C2 only. The LTC4364 FB and sense boxes stay inside the macromodel. The 20 Monte Carlo decks use the same external parts and the same seed as notebook 04. Twenty traces are a sample picture, not a yield.

Measurements in the log: average V(OUT) from 50–90 ms and from 120–200 ms, average I(Rload) over that same surge window, V(TMR) at 250 ms, and `p_est`, the average of (V(IN)−V(OUT))·I(Rload). That power includes the Q2 drop and the sense resistor, so it is an upper estimate of the Q1 dissipation. A missing or non-finite measurement stops the batch.

The raw file stores some time stamps negative. The magnitude is the simulation time, and that is what the figures use. On the nominal run the 4 Ω load passes at about 11.7 V, then the macromodel holds about 20.3 V and 5.1 A until TMR reaches 1.35 V and the output falls. The 120–200 ms average mixes that plateau with the off interval, so the Monte Carlo figure shows the fall time instead of that average. FB and the UV/OV corners do not move this waveform. C2 moves the fall time. R3 moves the clamp by a few tenths of a volt.

A finished raw whose deck digest matches is reused unless `FORCE_RERUN` is set.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source(ltspice=True)),
        md("## Results"),
        code(
            """from surge_stopper_design import ltspice_deck, ltspice_io
out = ROOT / 'results' / 'ltspice_preview'
# The preview decks and raw files are already solved. Rewriting them from the
# current .asc changes the digest and would launch the 29-deck batch again.
nom = out / 'surge_nom.asc'
wc = [out / f'surge_{name}.asc' for name in ltspice_deck.WC_LABELS]
mc_paths = [out / f'mc_{i:03d}.asc' for i in range(N_LTSPICE_MC)]
missing = [path.name for path in [nom, *wc, *mc_paths] if not path.with_suffix('.raw').is_file()]
if missing:
    raise FileNotFoundError('LTspice raw missing, and this notebook is not regenerating decks: ' + ', '.join(missing))
print('nominal', nom.name)
print('worst case', [path.name for path in wc])
print('monte carlo', len(mc_paths))
decks = []
if RUN_LTSPICE_NOM:
    decks.append(nom)
if RUN_LTSPICE_WC:
    decks.extend(wc)
if RUN_LTSPICE_MC:
    decks.extend(mc_paths)
ran = ltspice_io.run_decks(decks, force=FORCE_RERUN)
display(ran.drop(columns=['raw']))
hot = analysis.surge(p)

def _wave(path):
    raw = ltspice_io.read_raw(path.with_suffix('.raw'))
    return (
        ltspice_io.trace(raw, 'time'),
        ltspice_io.trace(raw, 'v(in)'),
        ltspice_io.trace(raw, 'v(out)'),
        ltspice_io.trace(raw, 'i(rload)'),
        ltspice_io.trace(raw, 'v(tmr)'),
    )

t, vin, vout, current, tmr = _wave(nom)
plots.show(plots.plot_ltspice_nominal(
    t, vin, vout, current, tmr, FIG / '05_ltspice_nominal.png',
    p.surge_start, p.surge_end, hot.t_fault,
))
traces = {}
for path in wc:
    key = path.stem.replace('surge_', '')
    tt, _vin, vv, _i, _tm = _wave(path)
    traces[ltspice_deck.WC_LABELS.get(key, key)] = (tt, vv)
plots.show(plots.plot_ltspice_wc(traces, FIG / '05_ltspice_wc.png', hot.t_fault, p.surge_start))
bundle = []
for path in mc_paths:
    tt, _vin, vv, _i, _tm = _wave(path)
    bundle.append((tt, vv))
mc_meas = ran[ran.deck.str.startswith('mc_')]
plots.show(plots.plot_ltspice_mc(bundle, (t, vout), mc_meas, FIG / '05_ltspice_mc.png'))
provenance.save_result(ran.drop(columns=['raw']), ROOT / 'results' / 'ltspice_batch.csv', p, {'notebook': '02_ltspice.ipynb', 'seed': SEED, 'force_rerun': FORCE_RERUN})
"""
        ),
        md(
            """### Nominal waveform window

The picture is the LTspice plot of `results/ltspice_preview/surge_nom.raw`. The top pane is Q1 dissipation, `(V(in)-V(n001))*Id(Q1)`. Q1 is the series FDB33N25. The middle pane is the load current. The bottom pane is the input and the output voltage. The hand-drawn sheet is not edited.
"""
        ),
        code(
            """from surge_stopper_design import artifacts
pane = artifacts.ltspice_waveform(FIG / '05_ltspice_waveforms.png', force=FORCE_RERUN)
if pane is None:
    print('LTspice did not draw the waveform window. No substitute plot was made.')
else:
    plots.show(pane)
    print('LTspice waveform window. Top: Q1 power. Middle: I(Rload). Bottom: V(in) and V(out).')
"""
        ),
        md(
            """### Hand-drawn schematic

The picture is a window capture of `LTSpice/LTC4364-2_nominal.asc` opened in LTspice. The file is not edited for this notebook. If LTspice does not draw the sheet, the cell says so and does not substitute another drawing.
"""
        ),
        code(
            """from surge_stopper_design import artifacts
shot = artifacts.ltspice_schematic(FIG / '05_ltspice_schematic.png', force=FORCE_RERUN)
if shot is None:
    print('LTspice did not draw LTSpice/LTC4364-2_nominal.asc. No substitute schematic was made.')
else:
    plots.show(shot)
    print('Window capture of the hand-drawn LTspice schematic. The .asc file was not edited.')
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("02_ltspice.ipynb"),
    ]


def nb06() -> list[dict]:
    return [
        md(
            """# 07 — Temperature

Resistors move with the BOM tempco. R3 uses its own tempco. FET RDS(on) moves from the 25 °C value toward the hot value stored on the BOM. Q1's factor of 2.0 at 150 °C is an assumption; the saved FDB33N25 PDF does not give that number. Q2 uses the published 80 mΩ typical at 175 °C.

The LTC4364 min/max boxes already cover temperature. They are not given a second slope.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.temperature import sweep
frame = sweep(p)
display(frame.head(3))
display(frame.tail(3))
plots.show(plots.plot_temperature(frame, FIG / '06_temperature.png'))
from surge_stopper_design import thermal
tabs_path = ROOT / 'results' / 'kitherm' / 'baseline_tabs.json'
print('The curve above is analytical RDS(on) and resistor tempco. The KiTherm point below is steady 12 V conduction at 25 °C. It is not a point on that curve, and it is not the surge.')
if tabs_path.exists():
    tabs = json.loads(tabs_path.read_text())
    loss = thermal.conduction_12v(p)
    for ref, theta, screen in (('Q1', p.theta_jc_q1, p.tjmax_q1), ('Q2', p.theta_jc_q2, p.tjmax_q2)):
        tab = tabs[ref]['t_tab']
        junction = thermal.junction_from_tab(loss[ref], tab, theta)
        print(ref, 'KiTherm tab', round(tab, 2), '°C; junction', round(junction, 2), '°C; screen', screen, '°C; 12 V loss', round(loss[ref], 3), 'W')
else:
    print('No KiTherm tabs yet. Notebook 12 writes results/kitherm/baseline_tabs.json.')
provenance.save_result(frame, ROOT / 'results' / 'temp_analytical.csv', p, {'notebook': '07_temperature_sweep.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("07_temperature_sweep.ipynb"),
    ]


def nb07() -> list[dict]:
    return [
        md(
            """# 05 — One-at-a-time spans

Each bar is the change from the low tolerance to the high tolerance of one part, with the others at nominal. Bar length is not a joint worst case. The parts are R5, R6, R3, R1, R2, R10, and C2.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.sensitivity import full_sensitivity
sens = full_sensitivity(p)
display(sens)
plots.show(plots.plot_tornado(sens, 'vreg', FIG / '07_tornado_vreg.png', 'VREG', 'V'))
plots.show(plots.plot_tornado(sens, 't_fault_4ohm', FIG / '07_tornado_tfault.png', '92 V, 4 Ω fault time', 'ms', scale=1e3))
plots.show(plots.plot_tornado(sens, 'ilim', FIG / '07_tornado_ilim.png', 'Current limit at 5 V OUT', 'A'))
provenance.save_result(sens, ROOT / 'results' / 'sensitivity.csv', p, {'notebook': '05_sensitivity.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("05_sensitivity.ipynb"),
    ]


def nb08() -> list[dict]:
    return [
        md(
            """# 06 — Derating and SOA

Dissipation is compared with `DERATE` times the rating on the BOM. R9 is checked against an assumed 0.25 W package because the schematic does not state one. A fail is reported. The rating is not raised to hide it.

Rload is the external test load. It is not screened as a board resistor. Q1's surge P²t is compared with `SOA_P2T`. That limit is empty until a datasheet SOA point is entered, and an empty limit is a GAP, not a pass. The steady-state KiTherm run is not this surge.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design import thermal
power = thermal.power_table(p)
display(power)
print('SOA row:', thermal.soa_row(p))
print('12 V max-RDS conduction, the KiTherm source:', thermal.conduction_12v(p))
plots.show(plots.plot_power(power, FIG / '08_power.png'))
print('Q1 P²t is a GAP until a datasheet SOA number is entered. The red R9 bar is over its derated limit.')
# Analytical still-air check from the datasheet RθJA. Independent of the mesh.
loss = thermal.conduction_12v(p)
print('Q1 junction from datasheet RθJA, 25 °C ambient:', round(p.t_amb + loss['Q1'] * p.theta_ja_q1, 2), '°C')
tabs_path = ROOT / 'results' / 'kitherm' / 'baseline_tabs.json'
print('KiTherm junctions use the tab temperature plus datasheet RθJC times the same 12 V loss. The 92 V watts are not turned into a temperature.')
if tabs_path.exists():
    tabs = json.loads(tabs_path.read_text())
    for ref, theta, screen in (('Q1', p.theta_jc_q1, p.tjmax_q1), ('Q2', p.theta_jc_q2, p.tjmax_q2)):
        tab = tabs[ref]['t_tab']
        junction = thermal.junction_from_tab(loss[ref], tab, theta)
        print(ref, 'tab', round(tab, 2), '°C; junction', round(junction, 2), '°C; screen', screen, '°C;', 'PASS' if junction <= screen else 'FAIL')
else:
    print('No KiTherm tabs yet. Notebook 12 writes results/kitherm/baseline_tabs.json.')
provenance.save_result(power, ROOT / 'results' / 'thermal.csv', p, {'notebook': '06_derating_soa.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("06_derating_soa.ipynb"),
    ]


def nb09() -> list[dict]:
    return [
        md(
            """# 09 — Supply budget

Currents are the conducting interval: the 12 V pass, the 92 V flat top until the timer opens, the 0.5 A clamp, and a 12 V output short. Input current is the load plus the zener plus the typical ICC. It is not the average over the one-second transient.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.supply_budget import table
budget = table(p)
display(budget)
plots.show(plots.plot_supply(budget, FIG / '09_supply.png'))
provenance.save_result(budget, ROOT / 'results' / 'supply_budget.csv', p, {'notebook': '09_supply_budget.ipynb', 'seed': SEED})
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("09_supply_budget.ipynb"),
    ]


def nb10() -> list[dict]:
    return [
        md(
            """# 10 — Piecewise waveform

The blue trace is the closed form. It holds 92 V as a flat pulse from 100 ms to 250 ms. The 10 µs edges are omitted. TMR ramps until HGATE opens, then one cool-down discharge is drawn. The 32 cool-down cycles are inside `t_cool`, not drawn one by one.

The green trace is the nominal LTspice run from notebook 05. Its source is the hand-drawn sheet: a step to 92 V, then a ramp back to 12 V over 250 ms. The figure is the first 400 ms, where the two sources can be compared. This notebook runs that deck only when the raw file is missing.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design import timedomain, ltspice_deck, ltspice_io
wave = timedomain.waveform(p)
hot = analysis.surge(p)
raw_path = ROOT / 'results' / 'ltspice_preview' / 'surge_nom.raw'
if not raw_path.exists() or FORCE_RERUN:
    deck = ltspice_deck.write_nominal(raw_path.parent, p)
    ltspice_io.run_deck(deck, force=FORCE_RERUN)
    raw_path = deck.with_suffix('.raw')
lt_time = lt_vin = lt_vout = lt_tmr = None
if raw_path.exists():
    raw = ltspice_io.read_raw(raw_path)
    lt_time = ltspice_io.trace(raw, 'time')
    lt_vin = ltspice_io.trace(raw, 'v(in)')
    lt_vout = ltspice_io.trace(raw, 'v(out)')
    lt_tmr = ltspice_io.trace(raw, 'v(tmr)')
plots.show(plots.plot_waveform(
    wave, FIG / '10_waveform.png', p.surge_start, p.surge_end, hot.t_fault,
    lt_time, lt_vout, lt_vin, lt_tmr,
))
print('analytical 4 Ω mode', hot.mode, 't_fault_ms', round(hot.t_fault * 1e3, 2), 'gate_stays_up', hot.gate_stays_up)
print('0.5 A comparison', analysis.compare_half_amp(p).mode, 'gate_stays_up', analysis.compare_half_amp(p).gate_stays_up)
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("10_time_domain.ipynb"),
    ]


def nb11() -> list[dict]:
    return [
        md(
            """# 11 — Faults

A near-short uses the low-OUT sense box, 25 mV typical. The soonest HGATE-off corner is the minimum timer capacitor with the maximum timer current (`which='min'`).

An input short leaves Cload holding the output. The hold-up time is C·(Vstart−Vstop)/I with Vstop at 6 V. Q2 then sees about that held-up voltage, which is the screening value against 80% of 100 V.

Reverse input is screened at the LTC4364 absolute-maximum VIN of −40 V with the output still up. That voltage is across Q2. It is a rating screen, not a tested reverse-recovery result.

The -2 retries after the cool-down only once the OV pin has fallen. While the input is still in overvoltage, retry stays blocked. The -1 would stay off until a power cycle even after OV released. This BOM is the -2.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from dataclasses import replace
short_12 = analysis.solve(p, p.vin_nom, r_load=1e-4)
short_92 = analysis.solve(p, p.vin_surge, r_load=1e-4)
soon = analysis.solve(replace(p, c_tmr=p.c_tmr * (1 - p.c_tmr_tol)), p.vin_surge, which='min')
print('12 V short', short_12.mode, 'I', round(short_12.i_load, 3), 't_ms', round(short_12.t_fault * 1e3, 2))
print('92 V short', short_92.mode, 'I', round(short_92.i_load, 3), 'P_Q1', round(short_92.p_q1, 1), 't_ms', round(short_92.t_fault * 1e3, 2))
print('soonest 4 Ω off, C min and max timer current, t_ms', round(soon.t_fault * 1e3, 2), 'gate_stays_up', soon.gate_stays_up)
print('hold-up to 6 V, ms', round(analysis.holdup_s(p) * 1e3, 3))
print('Q2 VDS screen while the output is held at the 12 V pass voltage:', round(analysis.nominal(p).vout, 3), 'V')
v_rev = 40.0
print('Q2 VDS if VIN is -40 V and OUT is still the pass voltage:', round(analysis.nominal(p).vout + v_rev, 3), 'V')
print('80% of Q2 BVDSS:', 0.8 * p.vds_q2, 'V')
print('Retry: OV above threshold blocks the -2 cool-down restart. The -1 would latch off.')
names = ['12 V short', '92 V short', '4 Ω nominal', 'soonest C2 corner']
fault_ms = [short_12.t_fault * 1e3, short_92.t_fault * 1e3, analysis.surge(p).t_fault * 1e3, soon.t_fault * 1e3]
hold_ms = analysis.holdup_s(p) * 1e3
plots.show(plots.plot_faults(names, fault_ms, FIG / '11_faults.png', hold_ms))
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("11_limits_and_faults.ipynb"),
    ]


def nb_pcb() -> list[dict]:
    return [
        md(
            """# 12 — KiCad board, layer by layer

The finished board is `kicad/surge_stopper.kicad_pcb`, 70 mm by 50 mm, 1.6 mm, four copper layers. Backplane placed the twenty footprints and routed them. The steps are in notebook 13. This page is the finished layout, one layer at a time.

Every plot uses the same axes: x to the right, y downward, the KiCad editor direction. F.Cu carries most of the tracks. In1.Cu is the ground zone. In2.Cu has a few tracks and no pour. B.Cu is drawn in the same orientation, not mirrored.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design import board_views
layers = board_views.layer_plots(FIG, force=FORCE_RERUN)
order = ('top', 'f_cu', 'in1', 'in2', 'b_cu')
names = {
    'top': 'Top copper and silkscreen',
    'f_cu': 'F.Cu',
    'in1': 'In1.Cu, ground zone',
    'in2': 'In2.Cu',
    'b_cu': 'B.Cu, same axes as the top',
}
for key in order:
    print(names[key])
    plots.show(layers[key])
movie = board_views.routing_movie(FIG / '13_backplane_routing.gif', FIG, force=FORCE_RERUN)
print('First placement. The parts are not in their final spots yet.')
plots.show(movie['placed'])
print('Final positions, with routing just started.')
plots.show(movie['tracks'])
print('Finished top copper.')
plots.show(movie['finished'])
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("12_kicad_pcb.ipynb"),
    ]


def nb_route() -> list[dict]:
    return [
        md(
            """# 13 — Backplane placement and routing

Backplane routed this board. The live window was not recorded, so there is no screen capture of the router running. What was saved is the board file after each step, in the KiCad git history under `kicad/`. This page plots those files in order and plays them as a movie.

The session started from an empty 70 mm by 50 mm board, placed the twenty footprints, grew the top copper, cleared it once, then routed again. The large step put on most of the nets and the vias. The inner ground zone came in near the end. The captions on the frames are those steps. The picture is F.Cu, the silkscreen, and the board edge, in the same orientation as notebook 12.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design import board_views
movie = board_views.routing_movie(FIG / '13_backplane_routing.gif', FIG, force=FORCE_RERUN)
print('The movie is the saved board at each Backplane step. It is not a recording of the Backplane window.')
plots.show(movie['gif'])
for key in ('placed', 'tracks', 'vias', 'finished'):
    print(key)
    plots.show(movie[key])
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("13_backplane_routing.ipynb"),
    ]


def nb12() -> list[dict]:
    return [
        md(
            """# 14 — KiTherm, Q1 and Q2 at the 12 V conduction loss

KiTherm is a steady-state solve. The heat sources are the 12 V I²RDS(on) losses at maximum RDS(on), from `thermal.conduction_12v`. Surge power is not a heat source here. A steady-state model of the 92 V pulse would report a temperature the pulse never reaches.

The junction figure is the tab solid temperature plus the datasheet RθJC times that same 12 V power. KiTherm does not report a junction. The sum is ours. Q1 is screened at 150 °C and Q2 at 175 °C.

The first mesh is the project default. The second mesh is finer. Both are still air, 25 °C, emissivity 0.9, 16.09 W/m²K on the top and the edges, 8.05 W/m²K on the bottom. The heat sources are the 12 V, 4 Ω conduction losses. The 92 V pulse, about 359 W for about 54 ms, is not applied as a steady source.

KiCad 10.99 stores each footprint pose as `(transform)`. KiTherm reads `(at)`, so the solve uses `thermal/surge_stopper_kitherm.kicad_pcb`, regenerated from `kicad/surge_stopper.kicad_pcb`. The routed board file is not rewritten.

The isometric board picture is `kicad-cli pcb render --rotate -45,0,45 --perspective --floor` of that routed board. The isometric thermal pictures use the same surface and the same inferno scale as the overhead maps, from a true isometric camera. There is no extra light, so a temperature is the same color in both. Q1 is about 0.79 W and Q2 is about 0.30 W. The flat maps remain in the page.

### Surge transient

The surge is a separate Elmer solve on the same baseline mesh. gmsh is not asked to mesh again. The board starts at the steady 12 V field, then Q1 and Q2 follow the LTspice power, including the ~359 W peak on Q1. The color scale of those frames is wider than the 12 V map and is fixed for the whole pulse. The number is the temperature of the package solid. There is no separate die in the mesh, so it is not a junction.

"""
            + READ
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design import thermal, artifacts
loss = thermal.conduction_12v(p)
print('KiTherm powers, watt:', {k: round(v, 5) for k, v in loss.items()})
from surge_stopper_design import board_views
print('Layout and temperature use the same axes. x increases to the right. y increases downward. Q1 is the lower-left package. Q2 is to its right.')
plots.show(board_views.layer_plots(FIG, force=FORCE_RERUN)['top'])
plots.show(board_views.aligned_thermal(FIG / '14_thermal_top.png', 'top', force=FORCE_RERUN))
plots.show(board_views.aligned_thermal(FIG / '14_thermal_bottom.png', 'bottom', force=FORCE_RERUN))
print('Fine mesh of the same board. Q1 is still the lower-left package.')
plots.show(board_views.aligned_thermal(FIG / '14_thermal_fine_top.png', 'top', FORCE_RERUN, 'fine'))
iso, top = artifacts.kicad_board(FIG / '12_pcb_iso.png', FIG / '12_pcb_top.png', force=FORCE_RERUN)
plots.show(iso)
plots.show(top)
artifacts.kitherm_report(p, force=FORCE_RERUN)
base = json.loads((ROOT / 'results' / 'kitherm' / 'baseline_results.json').read_text())
fine = json.loads((ROOT / 'results' / 'kitherm' / 'fine_results.json').read_text())
tabs = json.loads((ROOT / 'results' / 'kitherm' / 'baseline_tabs.json').read_text())
print('baseline T_max_C', round(base['T_max_C'], 2), 'energy_error_pct', base.get('energy_error_pct'))
print('fine T_max_C', round(fine['T_max_C'], 2), 'energy_error_pct', fine.get('energy_error_pct'))
for src in base.get('sources', []):
    print(' ', src['ref'], 'package T_max', round(src['T_max_C'], 2))
display(tabs)
labels = ['Q1 FDB33N25', 'Q2 FDB3682']
tab_c = [tabs['Q1']['t_tab'], tabs['Q2']['t_tab']]
junction = [
    thermal.junction_from_tab(loss['Q1'], tab_c[0], p.theta_jc_q1),
    thermal.junction_from_tab(loss['Q2'], tab_c[1], p.theta_jc_q2),
]
plots.show(plots.plot_junction(labels, tab_c, junction, FIG / '12_junction.png', [p.tjmax_q1, p.tjmax_q2]))
iso_top, iso_bottom = artifacts.kitherm_isometric(
    FIG / '12_kitherm_iso_top.png', FIG / '12_kitherm_iso_bottom.png', force=FORCE_RERUN,
)
print('Q1', round(loss['Q1'], 3), 'W and Q2', round(loss['Q2'], 3), 'W are the 12 V conduction sources on these views. The surge is not a source.')
if iso_top is None:
    print('No isometric KiTherm image. The flat maps above are the KiTherm report.')
else:
    plots.show(iso_top)
    plots.show(iso_bottom)
print('Junction is the tab temperature plus datasheet RθJC times the 12 V power. Surge watts are not in this solve.')
"""
        ),
        md(
            """### Surge transient

Elmer integrates the heat equation on the baseline mesh. The initial temperature is the steady 12 V field above. Q1 and Q2 then dissipate the power from the saved nominal LTspice raw file. The color scale is fixed for the whole pulse, and it is wider than the 12 V map. The temperature is the package solid. The mesh has no separate die.
"""
        ),
        code(
            """from surge_stopper_design import transient_thermal
case = transient_thermal.solve(force=FORCE_RERUN)
if not case.get('ran'):
    print(case.get('reason', 'The transient was not run. The steady figures above still stand.'))
else:
    print(
        'Q1 package', round(case['q1_start_C'], 2), '°C before the step,',
        round(case['q1_peak_C'], 2), '°C at', round(case['q1_peak_s'] * 1e3, 1), 'ms,',
        round(case['end_C'], 2), '°C at the last sample.',
    )
    print(case['note'])
    plots.show(transient_thermal.plot_history(case, FIG / '12_transient_power.png'))
    frames = transient_thermal.render_frames(case, FIG)
    for name in ('before', 'peak', 'after'):
        plots.show(frames[name])
    plots.show(frames['gif'])
    print('Color scale', round(frames['scale'][0], 1), 'to', round(frames['scale'][1], 1), '°C, fixed for every frame.')
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("14_kitherm_mosfets.ipynb"),
    ]


def nb13() -> list[dict]:
    return [
        md(
            """# 15 — BetterSPICE of the hand-drawn sheet

`bspice import` reads `LTSpice/LTC4364-2_nominal.asc`. The first solve uses that sheet as imported, including the hand-drawn PWL: 0 V, 12 V at 10 µs, hold until 100.01 ms, step to 92 V at 100.02 ms, then a ramp back to 12 V at 350.02 ms. LTspice writes the second and third times as `+10u` and `+250m`. The importer stored the second `+10u` as an absolute 10 µs, which makes time go backwards, so the points written into the imported file are those same absolute times. The `.asc` is not edited.

`LTC4364-2.sub` is encrypted. ngspice reports that it has no `.subckt` named LTC4364-2. Only U1's model is then replaced, inside the imported sheet, by a behavioral subcircuit: a 12 V gate lift above SOURCE, an NPN that holds the sense voltage near 50 mV, and about 170 µA into the sheet's C2 so TMR reaches 1.35 V near the analytical fault time. The resistors, capacitors, MOSFET models, zener, connectors, and PWL stay. The notebook calls `bspice import` on that `.asc` and `bspice tran` on the imported file. The picture is the LTspice window of the same sheet. BetterSPICE's render draws the LTC4364 as a blank box, and `bspice report --svg` reads an SVG instead of writing one, so neither is the figure. The generated behavioral drawing is not used. Open the written `.bsc` in BetterSPICE to play the sheet the way the RC example plays. That player is the BetterSPICE application. The `bspice` command can import and solve, and it has no command that writes the moving sheet. Opening the application on this `.bsc` came up on a different circuit and did not run the transient, so this page does not include a recorded animation.

The analytical column is still the flat 92 V rectangle. During the hand-drawn ramp, VIN is already falling while the timer runs. The -2 cool-down is minutes, so this window stays off after the trip.

"""
        ),
        md("## Setup\n\n### Editable BOM"),
        code(boot_source()),
        md("## Results"),
        code(
            """from surge_stopper_design.betterspice_circuit import run_case
case = run_case(p, ROOT / 'results' / 'betterspice', FIG, force=FORCE_RERUN)
table = case['table'].copy()

def _nice(value, unit):
    if isinstance(value, float) and value != value:
        return 'n/a'
    if abs(value) < 1e-6:
        value = 0.0
    if unit == 's':
        return f'{value * 1e3:.2f} ms'
    return f'{value:.3f} {unit}'

table['betterspice'] = [_nice(v, u) for v, u in zip(table.betterspice, table.unit)]
table['analytical'] = [_nice(v, u) for v, u in zip(table.analytical, table.unit)]
display(table.drop(columns='unit'))
plots.show(case['render'])
plots.show(case['scope'])
print(case['note'])
print('circuit', case['circuit'])
print('Open that file in BetterSPICE to play the imported sheet.')
print('bspice import LTSpice/LTC4364-2_nominal.asc')
print('bspice tran', case['circuit'])
print('bspice report --svg expects an SVG the editor already wrote. It does not draw this sheet. The figure above is the LTspice window of the same .asc.')
"""
        ),
        md("## Limits\n\nA pass on this page is the listed check against the rating on the BOM. It is not loop stability, a Kelvin-layout proof, or a hardware qualification.\n\n## Verdict"),
        verdict_cell("15_betterspice.ipynb"),
    ]


def main() -> None:
    write_nb("01_analytical_operating_point.ipynb", nb01())
    write_nb("02_ltspice.ipynb", nb05())
    write_nb("03_monte_carlo.ipynb", nb04())
    write_nb("04_worst_case.ipynb", nb03())
    write_nb("05_sensitivity.ipynb", nb07())
    write_nb("06_derating_soa.ipynb", nb08())
    write_nb("07_temperature_sweep.ipynb", nb06())
    write_nb("08_ngspice_vs_analytical.ipynb", nb02())
    write_nb("09_supply_budget.ipynb", nb09())
    write_nb("10_time_domain.ipynb", nb10())
    write_nb("11_limits_and_faults.ipynb", nb11())
    write_nb("12_kicad_pcb.ipynb", nb_pcb())
    write_nb("13_backplane_routing.ipynb", nb_route())
    write_nb("14_kitherm_mosfets.ipynb", nb12())
    write_nb("15_betterspice.ipynb", nb13())


if __name__ == "__main__":
    main()
