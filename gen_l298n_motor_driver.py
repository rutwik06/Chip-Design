"""Generate an L298N dual H-bridge motor driver KiCad schematic."""
import json
import sys
from pathlib import Path

SKILL_DIR = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL_DIR)

from engine.schematic_engine import SchematicEngine  # noqa: E402

# The local generator's centering pass can corrupt embedded symbol pin coords.
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None
# This design defines explicit PWR_FLAG symbols for VMOTOR and +5V_LOGIC.
# Disable the generator's automatic GND flag insertion to avoid a false power short.
SchematicEngine._place_power_flags = lambda self, nets: None

from generate import generate_schematic  # noqa: E402

HERE = Path(__file__).resolve().parent
CIRCUIT_PATH = HERE / "l298n_motor_driver.json"
OUTPUT_PATH = HERE / "l298n_motor_driver.kicad_sch"


def main() -> None:
    circuit = json.loads(CIRCUIT_PATH.read_text(encoding="utf-8"))
    generate_schematic(circuit, str(OUTPUT_PATH), validate=False, paper_size="A3")
    print(f"Generated: {OUTPUT_PATH}")
    print(json.dumps({"components": len(circuit["components"]), "nets": len(circuit["nets"])}))


if __name__ == "__main__":
    main()
