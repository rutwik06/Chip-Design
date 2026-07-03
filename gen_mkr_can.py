"""Generate an Arduino MKR CAN Shield schematic (.kicad_sch) — FAITHFUL to Arduino's
official reference (ASX00005, ASX00005-schematics.pdf).

CAN / interface section matched to Arduino's reference:
  - MCP2515-xSO  CAN controller (SPI, 16 MHz crystal)        [U1]
  - TJA1049T-3   3.3 V-logic CAN transceiver                  [U2]  (VIO=3.3V, VCC=5V)
  - 16 MHz crystal on OSC1/OSC2 with NO load caps (matches Arduino)
  - 3x 100n decoupling (U1 VDD / U2 VCC / U2 VIO)
  - 120R CANH-CANL termination; 2x PESD0402 ESD clamps (CANH/CANL -> GND)
  - 10k2 pull-ups: RESET, INT, and STB (STB->HIGH = normal mode)
  - 4-pin CAN header (CANH, CANL, GND, +V)
  - no status LED (Arduino's reference has none)

NOT included (TPS54232 buck + 7-24V battery input): the TPS54232 symbol is absent
from this KiCad install, so that power section is omitted here and offered as a
follow-up. +5V/+3V3 are sourced from the MKR host header as a faithful stand-in.

Centering is monkeypatched out (memory: corrupts lib_symbols pin coords).
"""
import sys
SKILL = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL)
from engine.schematic_engine import SchematicEngine  # noqa: E402
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None
from generate import generate_schematic  # noqa: E402

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.kicad_sch"
YA, YB = 101.6, 203.2

circuit = {
    "components": [
        # Row A — main chain
        {"ref": "J1", "type": "Connector_Generic:Conn_01x08", "value": "MKR_Host",  "x":  50.8, "y": YA},
        {"ref": "U1", "type": "Interface_CAN_LIN:MCP2515-xSO",  "value": "MCP2515",  "x": 152.4, "y": YA},
        {"ref": "U2", "type": "Interface_CAN_LIN:TJA1049T-3",   "value": "TJA1049",  "x": 304.8, "y": YA},
        {"ref": "J2", "type": "Connector_Generic:Conn_01x04",   "value": "CAN_Bus",  "x": 406.4, "y": YA},
        # Row B — support
        {"ref": "Y1", "type": "crystal",   "value": "16MHz",   "x":  88.9, "y": YB},
        {"ref": "C3", "type": "capacitor", "value": "100n",    "x": 139.7, "y": YB},
        {"ref": "C4", "type": "capacitor", "value": "100n",    "x": 190.5, "y": YB},
        {"ref": "C5", "type": "capacitor", "value": "100n",    "x": 241.3, "y": YB},
        {"ref": "R1", "type": "resistor",  "value": "10k2",    "x": 292.1, "y": YB},  # STB pull-up
        {"ref": "R2", "type": "resistor",  "value": "10k2",    "x": 342.9, "y": YB},  # ~RESET pull-up
        {"ref": "R3", "type": "resistor",  "value": "10k2",    "x": 393.7, "y": YB},  # ~INT pull-up
        {"ref": "R4", "type": "resistor",  "value": "120",     "x": 444.5, "y": YB},  # CAN termination
        {"ref": "D1", "type": "diode",     "value": "PESD0402","x": 495.3, "y": YB},  # ESD CANH
        {"ref": "D2", "type": "diode",     "value": "PESD0402","x": 546.1, "y": YB},  # ESD CANL
    ],
    "nets": [
        {"name": "+5V",    "pins": [{"ref": "J1", "pin": "1"}, {"ref": "U2", "pin": "3"}, {"ref": "C4", "pin": "1"}, {"ref": "J2", "pin": "4"}]},
        {"name": "+3V3",   "pins": [{"ref": "J1", "pin": "2"}, {"ref": "U1", "pin": "18"}, {"ref": "U2", "pin": "5"},
                                    {"ref": "C3", "pin": "1"}, {"ref": "C5", "pin": "1"},
                                    {"ref": "R1", "pin": "1"}, {"ref": "R2", "pin": "1"}, {"ref": "R3", "pin": "1"}]},
        {"name": "GND",    "pins": [{"ref": "J1", "pin": "3"}, {"ref": "C3", "pin": "2"}, {"ref": "C4", "pin": "2"},
                                    {"ref": "C5", "pin": "2"}, {"ref": "U1", "pin": "9"}, {"ref": "U2", "pin": "2"},
                                    {"ref": "D1", "pin": "A"}, {"ref": "D2", "pin": "A"}, {"ref": "J2", "pin": "3"}]},
        {"name": "SCK",    "pins": [{"ref": "J1", "pin": "4"}, {"ref": "U1", "pin": "13"}]},
        {"name": "MISO",   "pins": [{"ref": "J1", "pin": "5"}, {"ref": "U1", "pin": "15"}]},
        {"name": "MOSI",   "pins": [{"ref": "J1", "pin": "6"}, {"ref": "U1", "pin": "14"}]},
        {"name": "CS",     "pins": [{"ref": "J1", "pin": "7"}, {"ref": "U1", "pin": "16"}]},
        {"name": "INT",    "pins": [{"ref": "J1", "pin": "8"}, {"ref": "U1", "pin": "12"}, {"ref": "R3", "pin": "2"}]},
        {"name": "TX_CAN", "pins": [{"ref": "U1", "pin": "1"}, {"ref": "U2", "pin": "1"}]},
        {"name": "RX_CAN", "pins": [{"ref": "U1", "pin": "2"}, {"ref": "U2", "pin": "4"}]},
        {"name": "OSC1",   "pins": [{"ref": "U1", "pin": "8"}, {"ref": "Y1", "pin": "1"}]},
        {"name": "OSC2",   "pins": [{"ref": "U1", "pin": "7"}, {"ref": "Y1", "pin": "2"}]},
        {"name": "CANH",   "pins": [{"ref": "U2", "pin": "7"}, {"ref": "R4", "pin": "1"}, {"ref": "D1", "pin": "K"}, {"ref": "J2", "pin": "1"}]},
        {"name": "CANL",   "pins": [{"ref": "U2", "pin": "6"}, {"ref": "R4", "pin": "2"}, {"ref": "D2", "pin": "K"}, {"ref": "J2", "pin": "2"}]},
        {"name": "nRESET", "pins": [{"ref": "U1", "pin": "17"}, {"ref": "R2", "pin": "2"}]},
        {"name": "STB",    "pins": [{"ref": "U2", "pin": "8"}, {"ref": "R1", "pin": "2"}]},
    ],
}

generate_schematic(circuit, OUT, validate=False)
print("WROTE", OUT)
print(f"components={len(circuit['components'])} nets={len(circuit['nets'])}")
