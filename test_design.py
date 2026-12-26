"""Closed-form checks. Run: python test_design.py"""

from __future__ import annotations

from surge_stopper_design import analysis
from surge_stopper_design.params import CHIP, CircuitParams


def test_datasheet_divider_targets() -> None:
    p = CircuitParams()
    vreg = 1.25 * (102e3 + 4.99e3) / 4.99e3
    assert abs(analysis.v_reg(p) - vreg) < 1e-9
    uv = 1.25 * (383e3 + 90.9e3 + 10e3) / (90.9e3 + 10e3)
    ov = 1.25 * (383e3 + 90.9e3 + 10e3) / 10e3
    assert abs(analysis.uv_falling(p) - uv) < 1e-9
    assert abs(analysis.ov_rising(p) - ov) < 1e-6
    assert abs(uv - 6.0) < 0.02
    assert abs(ov - 60.0) < 0.6


def test_design_example_timer_and_power() -> None:
    # Applications example: VCC = 14 V, OUT = 0, ITMR about 55 µA, CTMR = 47 nF.
    i = analysis.itmr_oc(14.0)
    assert abs(i - 55.36e-6) < 1e-9
    t_oc = 47e-9 * 1.35 / i
    assert abs(t_oc - 1.15e-3) < 0.02e-3
    # Short-circuit power they round to 45 W from 14 V * 32 mV / 10 mΩ.
    assert abs(14.0 * 0.032 / 0.010 - 44.8) < 1e-9
    assert analysis.i_limit(CircuitParams(), 5.0, "min") == 0.045 / 0.010


def test_this_bom_modes() -> None:
    p = CircuitParams()
    nom = analysis.nominal(p)
    assert nom.mode == "pass"
    assert 2.8 < nom.i_load < 3.0
    assert nom.vsense < CHIP.vsns_hi_min
    hot = analysis.surge(p)
    assert hot.mode == "current"
    assert abs(hot.i_load - 5.0) < 1e-6
    assert abs(hot.vout - 20.0) < 1e-6
    assert hot.t_fault < analysis.surge_width(p)
    assert hot.gate_stays_up is False
    ref = analysis.compare_half_amp(p)
    assert ref.mode == "voltage"
    assert abs(ref.vout - analysis.v_reg(p)) < 1e-9
    assert ref.t_fault > analysis.surge_width(p)
    assert ref.gate_stays_up is True


def test_vcc_zener() -> None:
    p = CircuitParams()
    assert analysis.vcc(p, 12.0) < 12.0
    assert abs(analysis.vcc(p, 92.0) - 68.0) < 1e-9
    assert analysis.zener_current(p, 12.0) == 0.0
    assert analysis.zener_current(p, 92.0) > 0.0


def test_bounds_stack() -> None:
    p = CircuitParams()
    lo, typ, hi = analysis.v_reg_bounds(p)
    assert lo < typ < hi
    div = analysis.uv_ov_bounds(p)
    assert div["uv_min"] < div["uv_typ"] < div["uv_max"]
    assert div["ov_min"] < div["ov_typ"] < div["ov_max"]


def main() -> None:
    test_datasheet_divider_targets()
    test_design_example_timer_and_power()
    test_this_bom_modes()
    test_vcc_zener()
    test_bounds_stack()
    print("test_design passed")


if __name__ == "__main__":
    main()
