"""Configure surge_stopper.thermal.json for the 12 V still-air solve.

Powers come from surge_stopper_design.thermal.conduction_12v. The board file
has no stack-up, so copper is set here: 70 µm on F.Cu, In1.Cu, In2.Cu, and
B.Cu, and the three dielectrics are thinned so the board stays 1.6 mm.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from surge_stopper_design.params import CircuitParams
from surge_stopper_design.thermal import conduction_12v

PROJ = Path(__file__).resolve().parent / "surge_stopper.thermal.json"
K = {
    "IC package body (effective)": 20.0,
    "Copper alloy leadframe (C194)": 260.0,
    "Mold compound (package)": 0.8,
}
# 4 * 0.07 mm copper, remainder split across the three default dielectrics.
LAYER_MM = {
    "F.Cu": 0.07,
    "In1.Cu": 0.07,
    "In2.Cu": 0.07,
    "B.Cu": 0.07,
    "dielectric 1": 0.44,
    "dielectric 2": 0.44,
    "dielectric 3": 0.44,
}


def part_info(ref: str) -> dict:
    proc = subprocess.run(
        ["kitherm", "part-inspect", str(PROJ), ref],
        capture_output=True, text=True, check=True,
    )
    text = proc.stdout
    return json.loads(text[text.index("{"):])


def solids_for(info: dict, power: float) -> list[dict]:
    solids = []
    for row in info["rows"]:
        suggestion = info["suggest"][row["id"]]
        role = suggestion["role"]
        material = suggestion["material"]
        solids.append({
            "id": row["id"],
            "name": row["name"],
            "rgb": row["rgb"],
            "volume_mm3": round(row["volume"], 4),
            "role": role,
            "material": material,
            "k": K[material],
            "power": power if role == "source" else 0.0,
        })
    return solids


def main() -> None:
    loss = conduction_12v(CircuitParams())
    powers = {"Q1": loss["Q1"], "Q2": loss["Q2"]}
    for ref, watts in powers.items():
        subprocess.run(
            ["kitherm", "sources", str(PROJ), "add", ref, "--power", repr(watts), "--type", "exposed_pad"],
            check=True,
        )
    project = json.loads(PROJ.read_text())
    by_ref = {src["ref"]: src for src in project["sources"]}
    for ref, watts in powers.items():
        info = part_info(ref)
        src = by_ref[ref]
        src["power"] = watts
        src["preset"] = "exposed_pad"
        src["contact"] = "pads"
        src["body_model"] = {
            "enabled": True,
            "file": "",
            "split": info.get("split") or {},
            "key": info["key"],
            "path": info["path"],
            "solids": solids_for(info, watts),
        }
    project["geometry"]["layer_thickness"] = LAYER_MM
    project["ambient_C"] = 25.0
    project["case"] = "baseline"
    project["boundaries"] = [
        {"name": "Up-facing: board, laminate", "type": "convection", "h": 16.09, "T": 25.0,
         "emissivity": 0.9, "surfaces": ["top_bare", "sources_top", "sources_sides"]},
        {"name": "Up-facing: copper", "type": "convection", "h": 16.09, "T": 25.0,
         "emissivity": 0.9, "surfaces": ["top_cu"]},
        {"name": "Down-facing: laminate", "type": "convection", "h": 8.05, "T": 25.0,
         "emissivity": 0.9, "surfaces": ["bottom_bare"]},
        {"name": "Down-facing: copper", "type": "convection", "h": 8.05, "T": 25.0,
         "emissivity": 0.9, "surfaces": ["bottom_cu"]},
        {"name": "Edges", "type": "convection", "h": 16.09, "T": 25.0,
         "emissivity": 0.9, "surfaces": ["edges"]},
    ]
    PROJ.write_text(json.dumps(project, indent=2) + "\n")
    for src in project["sources"]:
        heat = [s for s in src["body_model"]["solids"] if s["role"] == "source"]
        tab = max((s for s in src["body_model"]["solids"] if s["role"] == "conductor"),
                  key=lambda s: s["volume_mm3"])
        print(src["ref"], "power", src["power"], "heat solids", [s["id"] for s in heat],
              "largest conductor", tab["id"], tab["volume_mm3"])


if __name__ == "__main__":
    main()
