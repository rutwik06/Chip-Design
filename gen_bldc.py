"""Generate the BLDC driver schematic with centering disabled.

Centering corrupts lib_symbols pin coords (known schematic_gen bug), so it's disabled.
Components are placed on the 1.27mm grid; ERC is run separately via kicad-cli.
"""
import json, sys
from pathlib import Path

SKILL_DIR = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL_DIR)

from engine.schematic_engine import SchematicEngine  # noqa: E402
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None

from generate import generate_schematic  # noqa: E402

HERE = Path(__file__).resolve().parent
circuit = json.loads((HERE / "bldc_circuit.json").read_text())
out = HERE / "bldc_driver.kicad_sch"

generate_schematic(circuit, str(out), validate=False, paper_size="A3")
print(f"\nGenerated: {out}")
