"""Generate a flyback converter schematic (.kicad_sch).

Topology (NE555-driven, isolated-output flyback converter):
  PRIMARY  : J1 input -> C1 bulk cap -> T1 primary (pins 1/2)
             Q1 NMOS switch in series with primary -> GND
             R1+C2 RC snubber across primary
             R2 gate resistor + R3 gate pulldown
  CONTROL  : U1 NE555 astable (R5/R6/C4 timing, C5 CV bypass)
             drives Q1 gate through R2
  SECONDARY: D1 rectifier -> C3 output cap -> R4 load -> J2 output
             (isolated return = GNDS)

Connectivity is provided by global labels at every pin (the engine's
default), and power nets VCC/GND auto-receive PWR_FLAG. The centering
step is disabled because it corrupts lib_symbol pin coordinates.
"""

import sys
from pathlib import Path

SKILL_DIR = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL_DIR)

# Disable the buggy _center_on_sheet step BEFORE importing generate_schematic.
# It shifts pin coordinates inside lib_symbols, breaking pin alignment -> ERC errors.
from engine.schematic_engine import SchematicEngine  # noqa: E402
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None

from generate import generate_schematic  # noqa: E402

circuit = {
    "components": [
        # --- Input ---
        {"ref": "J1", "type": "connector_01x02", "value": "DC_IN",   "x": 27.94,  "y": 35.56},
        {"ref": "C1", "type": "C",               "value": "470uF",   "x": 27.94,  "y": 68.58},

        # --- Controller (NE555 astable) ---
        {"ref": "U1", "type": "Timer:NE555D",     "value": "NE555D",  "x": 78.74,  "y": 165.10},
        {"ref": "R5", "type": "R",                "value": "10k",     "x": 58.42,  "y": 116.84},
        {"ref": "R6", "type": "R",                "value": "56k",     "x": 96.52,  "y": 116.84},
        {"ref": "C4", "type": "C",                "value": "1nF",     "x": 116.84, "y": 167.64},
        {"ref": "C5", "type": "C",                "value": "10nF",    "x": 33.02,  "y": 198.12},

        # --- Primary power path ---
        {"ref": "T1", "type": "Device:Transformer_1P_1S", "value": "Flyback", "x": 177.80, "y": 86.36},
        {"ref": "Q1", "type": "Q_NMOS",           "value": "IRF540",  "x": 177.80, "y": 142.24},
        {"ref": "R1", "type": "R",                "value": "100",     "x": 132.08, "y": 81.28},   # snubber R
        {"ref": "C2", "type": "C",                "value": "4.7nF",   "x": 154.94, "y": 55.88},   # snubber C
        {"ref": "R2", "type": "R",                "value": "47",      "x": 132.08, "y": 142.24},  # gate resistor
        {"ref": "R3", "type": "R",                "value": "10k",     "x": 203.20, "y": 167.64},  # gate pulldown

        # --- Secondary (isolated) ---
        {"ref": "D1", "type": "D",                "value": "1N5819",  "x": 215.90, "y": 86.36},   # rectifier
        {"ref": "C3", "type": "C",                "value": "470uF",   "x": 248.92, "y": 119.38},  # output cap
        {"ref": "R4", "type": "R",                "value": "100",     "x": 281.94, "y": 86.36},   # load
        {"ref": "J2", "type": "connector_01x02",  "value": "DC_OUT",  "x": 330.20, "y": 119.38},
    ],
    "nets": [
        # Primary rail (POWER_NET -> PWR_FLAG drives NE555 power_in pins)
        {"name": "VCC",  "pins": [
            {"ref": "J1", "pin": "1"},
            {"ref": "C1", "pin": "1"},
            {"ref": "T1", "pin": "1"},      # primary AA
            {"ref": "R1", "pin": "1"},      # snubber top
            {"ref": "R5", "pin": "1"},      # 555 timing top
            {"ref": "U1", "pin": "VCC"},    # 555 pin 8 (power_in)
            {"ref": "U1", "pin": "R"},      # 555 RESET (pin 4) held high
        ]},
        {"name": "GND",  "pins": [
            {"ref": "J1", "pin": "2"},
            {"ref": "C1", "pin": "2"},
            {"ref": "Q1", "pin": "S"},      # switch source
            {"ref": "U1", "pin": "GND"},    # 555 pin 1 (power_in)
            {"ref": "C4", "pin": "2"},
            {"ref": "C5", "pin": "2"},
            {"ref": "R3", "pin": "2"},      # gate pulldown bottom
        ]},

        # Switch node + snubber
        {"name": "DRAIN", "pins": [
            {"ref": "T1", "pin": "2"},      # primary AB
            {"ref": "Q1", "pin": "D"},      # switch drain
            {"ref": "C2", "pin": "2"},      # snubber C bottom
        ]},
        {"name": "SNUB",  "pins": [
            {"ref": "R1", "pin": "2"},
            {"ref": "C2", "pin": "1"},
        ]},

        # Gate drive
        {"name": "PWM_DRV", "pins": [
            {"ref": "U1", "pin": "Q"},      # 555 output (pin 3)
            {"ref": "R2", "pin": "1"},
        ]},
        {"name": "GATE", "pins": [
            {"ref": "R2", "pin": "2"},
            {"ref": "Q1", "pin": "G"},      # NMOS gate
            {"ref": "R3", "pin": "1"},      # pulldown top
        ]},

        # 555 astable timing
        {"name": "DIS", "pins": [
            {"ref": "U1", "pin": "DIS"},    # pin 7
            {"ref": "R5", "pin": "2"},
            {"ref": "R6", "pin": "1"},
        ]},
        {"name": "THR", "pins": [
            {"ref": "U1", "pin": "THR"},    # pin 6
            {"ref": "U1", "pin": "TR"},     # pin 2 (tied to THR at timing cap)
            {"ref": "R6", "pin": "2"},
            {"ref": "C4", "pin": "1"},
        ]},
        {"name": "CV", "pins": [
            {"ref": "U1", "pin": "CV"},     # pin 5
            {"ref": "C5", "pin": "1"},
        ]},

        # Isolated secondary
        {"name": "SEC", "pins": [
            {"ref": "T1", "pin": "4"},      # secondary SB
            {"ref": "D1", "pin": "A"},      # rectifier anode
        ]},
        {"name": "VOUT", "pins": [
            {"ref": "D1", "pin": "K"},      # rectifier cathode
            {"ref": "C3", "pin": "1"},
            {"ref": "R4", "pin": "1"},
            {"ref": "J2", "pin": "1"},
        ]},
        {"name": "GNDS", "pins": [
            {"ref": "T1", "pin": "3"},      # secondary SA (isolated return)
            {"ref": "C3", "pin": "2"},
            {"ref": "R4", "pin": "2"},
            {"ref": "J2", "pin": "2"},
        ]},
    ],
}

OUT = str(Path(__file__).parent / "flyback_converter.kicad_sch")
generate_schematic(circuit, OUT, validate=False, paper_size="A3")
print("WROTE:", OUT)
