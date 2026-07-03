"""Generate a buck-converter schematic (.kicad_sch) — power stage only.

Topology (classic asynchronous buck):
  VIN -> [C_in] -> high-side NMOS(Q1) ->|--> SW node --> L1 --> VOUT -> [C_out] -> load(R1)
                                  |                |
                              freewheel diode D1 (K=SW, A=GND)

Gate drive (Q1.G) is brought out via header J2 (PWM, GND) so the input pin is driven
and ERC-clean. A specific controller IC is intentionally omitted (scope discipline:
deliver the canonical power stage; offer the controller as a next step).

Centering is monkeypatched out — see memory 'schematic-gen-centering-corrupts-lib-symbols':
the _center_on_sheet step shifts pin coords inside lib_symbols and breaks ERC.
"""
import sys, json
SKILL = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL)
from engine.schematic_engine import SchematicEngine  # noqa: E402
# Disable the corrupting centering step (do NOT edit engine source).
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None
from generate import generate_schematic  # noqa: E402

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/buck_converter.kicad_sch"

circuit = {
    "components": [
        {"ref": "J1", "type": "conn_01x02",      "value": "Vin_In",    "x":  50.8, "y": 101.6},
        {"ref": "C1", "type": "capacitor",       "value": "22uF",      "x": 127.0, "y": 101.6},  # C_in
        {"ref": "Q1", "type": "transistor_nmos", "value": "NMOS",      "x": 203.2, "y": 101.6},  # high-side switch
        {"ref": "D1", "type": "diode",           "value": "Schottky",  "x": 279.4, "y": 101.6},  # freewheel diode
        {"ref": "L1", "type": "inductor",        "value": "22uH",      "x": 355.6, "y": 101.6},  # LC filter L
        {"ref": "C2", "type": "capacitor",       "value": "22uF",      "x": 431.8, "y": 101.6},  # C_out
        {"ref": "R1", "type": "resistor",        "value": "10",        "x": 508.0, "y": 101.6},  # load
        {"ref": "J2", "type": "conn_01x02",      "value": "Gate_In",   "x": 584.2, "y": 101.6},  # PWM/gate drive header
    ],
    "nets": [
        {"name": "VIN",  "pins": [{"ref": "J1", "pin": "1"}, {"ref": "C1", "pin": "1"}, {"ref": "Q1", "pin": "D"}]},
        {"name": "GND",  "pins": [{"ref": "J1", "pin": "2"}, {"ref": "C1", "pin": "2"}, {"ref": "D1", "pin": "A"},
                                  {"ref": "C2", "pin": "2"}, {"ref": "R1", "pin": "2"}, {"ref": "J2", "pin": "2"}]},
        {"name": "SW",   "pins": [{"ref": "Q1", "pin": "S"}, {"ref": "D1", "pin": "K"}, {"ref": "L1", "pin": "1"}]},
        {"name": "VOUT", "pins": [{"ref": "L1", "pin": "2"}, {"ref": "C2", "pin": "1"}, {"ref": "R1", "pin": "1"}]},
        {"name": "PWM",  "pins": [{"ref": "J2", "pin": "1"}, {"ref": "Q1", "pin": "G"}]},
    ],
}

generate_schematic(circuit, OUT, validate=False)
print("WROTE", OUT)
print(json.dumps({"components": len(circuit["components"]), "nets": len(circuit["nets"])}))
