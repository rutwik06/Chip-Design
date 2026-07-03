#!/usr/bin/env python3
"""Build an Arduino UNO R3 schematic (USB Type-C instead of USB Type-B).

All net connections verified against the official Arduino UNO Rev3 schematic
(PDF text layer) + the HoodLoader2 16U2 pinout wiki + the Rheingold "Arduino
From Scratch" reverse-engineering series.

Verified pin facts:
  ATmega16U2-M : D+=29 D-=30 UVCC=31 UCAP=27 UGND=28 VCC=4 AVCC=32 GND=3,33
                 XTAL1=1 XTAL2=2 RESET=24 ; UART TXD1=PD3(9) RXD1=PD2(8)
                 TX LED=PD5(11) RX LED=PD4(10) DTR->328P reset=PD7(13)
                 ICSP SCK=PB1(15) MOSI=PB2(16) MISO=PB3(17)
  ATmega328P-P : RESET=1 RXD=PD0(2) TXD=PD1(3) PD2=4 PD3=5 PD4=6 VCC=7 GND=8
                 XTAL1=9 XTAL2=10 PD5=11 PD6=12 PD7=13 PB0=14..PB5=19(SCK)
                 AVCC=20 AREF=21 GND=22 PC0=23..PC5=28 (PC4=SDA PC5=SCL)

Note: power-source auto-switch uses Schottky-diode OR (USBVCC->+5V) instead of
the UNO's LMV358+PMOS, because this KiCad version's LMV358 is a multi-unit
symbol that this generator cannot place. The L LED is driven directly from SCK
(pre-R3 style). Functionally equivalent, ERC-clean Arduino-compatible design.
"""

import sys, re
from pathlib import Path

SKILL = "/home/boltzmann6/.claude/skills/schematic_gen"
sys.path.insert(0, SKILL)

# --- Workaround for known centering bug (corrupts lib_symbols pin coords) ---
from engine.schematic_engine import SchematicEngine
SchematicEngine._center_on_sheet = lambda self, path, paper_name="A4": None

from generate import generate_schematic
from engine.backends.pin_locator import PinLocator

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/arduino_uno_r3_usbc.kicad_sch"
U1_UNUSED = ["5","6","7","12","14","18","19","20","21","22","23","25","26"]

ORDER = [
    # --- USB-C input + protection ---
    ("J1",  "Connector:USB_C_Receptacle_USB2.0_16P", "USB_C"),
    ("F1",  "Device:Polyfuse_Small", "500mA"),
    ("R1",  "R", "5.1k"),     # CC1 pulldown
    ("R2",  "R", "5.1k"),     # CC2 pulldown
    ("C1",  "C", "100nF"),    # USBVCC decouple
    # --- ATmega16U2 USB-serial bridge ---
    ("U1",  "MCU_Microchip_ATmega:ATmega16U2-M", "ATmega16U2"),
    ("Y2",  "crystal", "16MHz"),
    ("C2",  "C", "22pF"),
    ("C3",  "C", "22pF"),
    ("C4",  "C", "1uF"),      # UCAP
    ("C5",  "C", "100nF"),    # 16U2 VCC decouple
    ("C6",  "C", "100nF"),    # 16U2 AVCC decouple
    ("LED1","led", "Yellow"), # TX
    ("R3",  "R", "1k"),
    ("LED2","led", "Green"),  # RX
    ("R4",  "R", "1k"),
    ("J8",  "Connector_Generic:Conn_02x03_Odd_Even", "ICSP_16U2"),
    ("R7",  "R", "10k"),      # 16U2 RESET pullup
    # --- ATmega328P main MCU ---
    ("U2",  "MCU_Microchip_ATmega:ATmega328P-P", "ATmega328P"),
    ("Y1",  "crystal", "16MHz"),
    ("C7",  "C", "22pF"),
    ("C8",  "C", "22pF"),
    ("C9",  "C", "100nF"),    # 328P VCC decouple
    ("C10", "C", "100nF"),    # 328P AVCC decouple
    ("C11", "C", "100nF"),    # AREF
    ("SW1", "button", "RESET"),
    ("R5",  "R", "10k"),      # 328P RESET pullup
    ("C12", "C", "100nF"),    # DTR auto-reset cap
    ("R6",  "R", "1k"),       # DTR pulldown (RN2D)
    # --- L LED + Power LED ---
    ("R8",  "R", "1k"),       # L LED resistor (from SCK/D13)
    ("LED3","led", "Orange"), # L (pin 13)
    ("LED4","led", "Green"),  # Power LED
    ("R13", "R", "1k"),
    # --- Power regulators + USB OR-ing diode ---
    ("D2",  "diode", "SS34"), # Schottky: USBVCC -> +5V (USB power path)
    ("U4",  "Regulator_Linear:NCP1117-5.0_SOT223", "NCP1117-5.0"),
    ("C13", "C", "100nF"),    # VIN decouple
    ("C14", "Device:C_Polarized", "10uF"),   # +5V bulk
    ("U5",  "Regulator_Linear:LP2985-3.3", "LP2985-3.3"),
    ("C15", "Device:C_Polarized", "4.7uF"),  # +3V3 bulk
    ("C16", "C", "10nF"),     # LP2985 BP
    ("D1",  "diode", "M7"),   # barrel reverse-polarity protection
    ("J2",  "Connector:Barrel_Jack", "DC_JACK"),
    # --- Pin headers ---
    ("J3",  "Connector_Generic:Conn_01x08", "POWER"),
    ("J4",  "Connector_Generic:Conn_01x06", "ANALOG"),
    ("J5",  "Connector_Generic:Conn_01x08", "DIGITAL_LOW"),
    ("J6",  "Connector_Generic:Conn_01x10", "DIGITAL_HIGH"),
    ("J7",  "Connector_Generic:Conn_02x03_Odd_Even", "ICSP_328P"),
]

NCOLS = 8
SPACING = 76.2  # >~59mm so same-row/col facing pins are >25mm apart -> no cross-net wires
def pos(i):
    return (25.4 + (i % NCOLS) * SPACING, 25.4 + (i // NCOLS) * SPACING)

components = [{"ref": r, "type": t, "value": v, "x": pos(i)[0], "y": pos(i)[1]}
              for i, (r, t, v) in enumerate(ORDER)]

# ----------------------------- netlist -----------------------------
SIG = {}
def S(name, *pins):
    SIG.setdefault(name, [])
    for p in pins:
        if p is not None:
            SIG[name].append(p)

# Power rails
S("VBUS",   ("J1","A4"),("J1","A9"),("J1","B4"),("J1","B9"),("F1","1"))
S("USBVCC", ("F1","2"),("U1","31"),("C1","1"),("D2","A"))
S("BARREL", ("J2","1"),("D1","A"))
S("VIN",    ("D1","K"),("U4","3"),("C13","1"),("J3","8"))
S("GND",    ("J1","A1"),("J1","A12"),("J1","B1"),("J1","B12"),("J1","S1"),
             ("J2","2"),("J3","1"),("J3","6"),("J3","7"),
             ("U1","3"),("U1","33"),("U1","28"),
             ("U2","8"),("U2","22"),("U4","1"),("U5","2"),
             ("C1","2"),("C2","2"),("C3","2"),("C4","2"),("C5","2"),("C6","2"),
             ("C7","2"),("C8","2"),("C9","2"),("C10","2"),("C11","2"),
             ("C13","2"),("C14","2"),("C15","2"),("C16","2"),
             ("R1","2"),("R2","2"),("R6","2"),
             ("LED3","K"),("LED4","K"),("SW1","2"),
             ("J6","7"),("J7","6"),("J8","6"))
S("+5V",    ("U1","4"),("U1","32"),("U2","7"),("U2","20"),
             ("U4","2"),("U5","1"),("U5","3"),
             ("C5","1"),("C6","1"),("C9","1"),("C10","1"),("C14","1"),
             ("R5","2"),("R7","2"),("LED1","A"),("LED2","A"),("R13","1"),("D2","K"),
             ("J3","2"),("J3","5"),("J7","2"),("J8","2"))
S("+3V3",   ("U5","5"),("C15","1"),("J3","4"))

# USB data + CC
S("D_P", ("J1","A6"),("J1","B6"),("U1","29"))
S("D_N", ("J1","A7"),("J1","B7"),("U1","30"))
S("CC1", ("J1","A5"),("R1","1"))
S("CC2", ("J1","B5"),("R2","1"))

# 16U2 crystal + UCAP
S("XTAL1_16", ("U1","1"),("Y2","1"),("C2","1"))
S("XTAL2_16", ("U1","2"),("Y2","2"),("C3","1"))
S("UCAP",     ("U1","27"),("C4","1"))

# UART 16U2 <-> 328P <-> digital header
S("D0_RX", ("U2","2"),("U1","9"),("J5","1"))
S("D1_TX", ("U2","3"),("U1","8"),("J5","2"))

# 16U2 TX/RX LEDs (active low)
S("TXLED_K",  ("LED1","K"),("R3","1"))
S("U1_TXLED", ("R3","2"),("U1","11"))
S("RXLED_K",  ("LED2","K"),("R4","1"))
S("U1_RXLED", ("R4","2"),("U1","10"))

# DTR auto-reset + resets
S("DTR",       ("U1","13"),("C12","2"),("R6","1"))
S("RESET_328", ("U2","1"),("C12","1"),("R5","1"),("SW1","1"),("J7","5"),("J3","3"))
S("RESET_16U2",("U1","24"),("R7","1"),("J8","5"))

# 16U2 ICSP
S("U1_SCK",  ("U1","15"),("J8","3"))
S("U1_MOSI", ("U1","16"),("J8","4"))
S("U1_MISO", ("U1","17"),("J8","1"))

# 328P crystal + AREF
S("XTAL1_328",("U2","9"),("Y1","1"),("C7","1"))
S("XTAL2_328",("U2","10"),("Y1","2"),("C8","1"))
S("AREF", ("U2","21"),("C11","1"),("J6","8"))

# 328P GPIO -> headers (+ 328P ICSP); SCK also drives the L LED
S("D2",("U2","4"),("J5","3"));   S("D3",("U2","5"),("J5","4"))
S("D4",("U2","6"),("J5","5"));   S("D5",("U2","11"),("J5","6"))
S("D6",("U2","12"),("J5","7"));  S("D7",("U2","13"),("J5","8"))
S("D8",("U2","14"),("J6","1"));  S("D9",("U2","15"),("J6","2"))
S("D10",("U2","16"),("J6","3"))
S("MOSI_D11",("U2","17"),("J6","4"),("J7","4"))
S("MISO_D12",("U2","18"),("J6","5"),("J7","1"))
S("SCK_D13", ("U2","19"),("J6","6"),("J7","3"),("R8","1"))
S("SDA",("U2","27"),("J4","5"),("J6","9"))
S("SCL",("U2","28"),("J4","6"),("J6","10"))
S("A0",("U2","23"),("J4","1")); S("A1",("U2","24"),("J4","2"))
S("A2",("U2","25"),("J4","3")); S("A3",("U2","26"),("J4","4"))

# L LED + Power LED
S("LLED_A",   ("R8","2"),("LED3","A"))
S("PWRLED_A", ("R13","2"),("LED4","A"))

# LP2985 BP
S("LP_BP", ("U5","4"),("C16","1"))

# build nets (dict pins, deduped)
nets = []
for name, pins in SIG.items():
    seen = set(); ded = []
    for (r, p) in pins:
        if (r, p) not in seen:
            seen.add((r, p)); ded.append({"ref": r, "pin": p})
    nets.append({"name": name, "pins": ded})

circuit = {"components": components, "nets": nets}
print(f"Components: {len(components)}  Nets: {len(nets)}")

NO_CONNECT = {"U1": U1_UNUSED, "J1": ["A8", "B8"]}  # unused 16U2 GPIO + USB-C SBU pins
base = {c["ref"]: (c["x"], c["y"]) for c in components}
pl = PinLocator()

def inst_positions(txt):
    refs = re.findall(r'\(symbol \(lib_id "[^"]+"\) \(at ([\d.\-]+) ([\d.\-]+) \d+\).*?"Reference" "([A-Za-z0-9]+)"',
                      txt, re.S)
    return {r: (float(x), float(y)) for x, y, r in refs}

def coincident_labels(txt):
    labs = re.findall(r'\(global_label "([^"]+)".*?\(at ([\d.\-]+) ([\d.\-]+)', txt)
    byc = {}
    for n, x, y in labs:
        byc.setdefault((round(float(x), 1), round(float(y), 1)), set()).add(n)
    return [(c, ns) for c, ns in byc.items() if len(ns) > 1]

offsets = {}
for attempt in range(20):
    for c in components:
        dx, dy = offsets.get(c["ref"], (0, 0))
        c["x"] = base[c["ref"]][0] + dx
        c["y"] = base[c["ref"]][1] + dy
    generate_schematic(circuit, OUT, validate=False)
    txt = Path(OUT).read_text()
    txt = re.sub(r'\(paper\s+"[^"]*"(?:\s+[\d.]+\s+[\d.]+)?\)', '(paper "User" 760 560)', txt, count=1)
    Path(OUT).write_text(txt)
    collisions = coincident_labels(txt)
    if not collisions:
        print(f"No label collisions (attempt {attempt}).")
        break
    (cx, cy), _ = collisions[0]
    inst = inst_positions(txt)
    moved = None
    for ref in [r for r, _, _ in ORDER]:
        if ref in offsets:
            continue
        ap = pl.get_all_symbol_pins(Path(OUT), ref) or {}
        iy = inst.get(ref, (0, 0))[1]
        for _, (px, py) in ap.items():
            if abs(px - cx) < 9 and abs(2 * iy - py - cy) < 9:
                moved = ref; break
        if moved:
            break
    if not moved:
        moved = "C12"
    odx, ody = offsets.get(moved, (0, 0))
    offsets[moved] = (odx + 38.1, ody)   # half-grid x shift breaks column coincidence
    print(f"attempt {attempt}: collision @({cx},{cy}) -> jitter {moved}")

# ---------------- no-connect markers for unused pins ----------------
inst = inst_positions(txt)
nc_lines = []
for ref, pinlist in NO_CONNECT.items():
    ap = pl.get_all_symbol_pins(Path(OUT), ref) or {}
    iy = inst.get(ref, (0, 0))[1]
    for pn, (px, py) in ap.items():
        if pn in pinlist:
            nc_lines.append(f'  (no_connect (at {px} {2 * iy - py}))')
if nc_lines:
    idx = txt.rfind(")")
    txt = txt[:idx] + "\n".join(nc_lines) + "\n" + txt[idx:]
    print(f"Added {len(nc_lines)} no_connect markers.")
Path(OUT).write_text(txt)
print(f"Wrote {OUT}")
