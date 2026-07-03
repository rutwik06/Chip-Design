"""Generate the NE555 LED-blinker schematic with centering disabled.

Centering is disabled because schematic_gen's `_center_on_sheet` applies a regex
text-offset that also shifts pin coordinates INSIDE `lib_symbols`, corrupting pin
positions and causing mass ERC errors. Components are already placed on the 1.27mm
grid, so centering is unnecessary.
"""
import json
import sys
from pathlib import Path

SKILL_DIR = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL_DIR)

# Disable the corrupting centering step BEFORE importing the engine's user.
from engine.schematic_engine import SchematicEngine  # noqa: E402
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None

from generate import generate_schematic  # noqa: E402

HERE = Path(__file__).resolve().parent
circuit = json.loads((HERE / "led_blinker_circuit.json").read_text())
out = HERE / "led_blinker.kicad_sch"

# validate=False -> run kicad-cli sch erc separately for a clean report
generate_schematic(circuit, str(out), validate=False, paper_size="A4")
print(f"\nGenerated: {out}")
