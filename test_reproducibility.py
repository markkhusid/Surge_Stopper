"""Seed, cache key, and deck-digest checks. Does not launch LTspice."""

from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import pandas as pd

from surge_stopper_design import ltspice_deck, monte_carlo, provenance
from surge_stopper_design.params import CircuitParams


class ReproducibilityTests(unittest.TestCase):
    def test_monte_carlo_seed(self):
        p = CircuitParams()
        a = monte_carlo.sample_metrics(p, n=40, seed=42)
        b = monte_carlo.sample_metrics(p, n=40, seed=42)
        c = monte_carlo.sample_metrics(p, n=40, seed=43)
        self.assertTrue(a.samples.equals(b.samples))
        self.assertFalse(a.samples.equals(c.samples))

    def test_model_digest_changes_simulation_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            deck = directory / "case.cir"
            deck.write_text(".include model.sub\n.end\n")
            model = directory / "model.sub"
            model.write_text(".include nested/part.inc\n")
            (directory / "nested").mkdir()
            part = directory / "nested" / "part.inc"
            part.write_text("R1 1 0 100\n")
            exe = directory / "sim.exe"
            exe.write_bytes(b"fake")
            first = provenance.simulation_key(deck, exe)[0]
            part.write_text("R1 1 0 101\n")
            second = provenance.simulation_key(deck, exe)[0]
            deck.write_text(".include model.sub\n* edited\n.end\n")
            third = provenance.simulation_key(deck, exe)[0]
            self.assertNotEqual(first, second)
            self.assertNotEqual(second, third)

    def test_result_status_misses_when_inputs_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.csv"
            p = CircuitParams()
            self.assertEqual(provenance.result_status(path, p), "NOT RUN")
            provenance.save_result(pd.DataFrame({"a": [1]}), path, p, {"seed": 42})
            self.assertTrue(provenance.result_status(path, p, {"seed": 42}).startswith("CURRENT"))
            self.assertTrue(provenance.result_status(path, replace(p, r_sns=0.011), {"seed": 42}).startswith("STALE"))
            self.assertTrue(provenance.result_status(path, p, {"seed": 43}).startswith("STALE"))

    def test_generated_deck_swaps_values_and_leaves_the_reference(self):
        reference = ltspice_deck.REFERENCE
        before = reference.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            path = ltspice_deck.write_from_reference(Path(tmp) / "surge_nom.asc", CircuitParams())
            text = path.read_text(encoding="utf-8", errors="replace")
            self.assertIn("SYMATTR Value 0.01", text)
            self.assertIn("SYMATTR InstName R3", text)
            self.assertIn("FLAG 2384 1184 TMR", text)
            self.assertIn("vout_pre", text)
            self.assertIn("p_est", text)
            self.assertNotIn("SYMATTR Value 10m", text)
        self.assertEqual(reference.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
