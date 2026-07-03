#!/usr/bin/env python3
"""Build a 2-layer .kicad_pcb LAYOUT for the BLDC driver from its netlist.

LAYOUT ONLY per scope rule: footprints placed + nets synced + Edge.Cuts outline.
NO routing, NO ground pour, NO vias, NO mounting holes (separate opt-in steps).
Motor is off-board via J2 (3-pin screw terminal on PHASE_U/V/W).
"""
import xml.etree.ElementTree as ET
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/bldc_driver.kicad_pcb"
NETXML = "/home/boltzmann6/chip_design/chip_design/rutwik/bldc_driver.net.xml"
FP = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I

FOOT = {
    "U2": ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"),
    "U3": ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"),
    "U4": ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"),
    "Q1": ("Package_TO_SOT_SMD", "TO-252-2"), "Q2": ("Package_TO_SOT_SMD", "TO-252-2"),
    "Q3": ("Package_TO_SOT_SMD", "TO-252-2"), "Q4": ("Package_TO_SOT_SMD", "TO-252-2"),
    "Q5": ("Package_TO_SOT_SMD", "TO-252-2"), "Q6": ("Package_TO_SOT_SMD", "TO-252-2"),
    "C1": ("Capacitor_SMD", "C_0805_2012Metric"), "C2": ("Capacitor_SMD", "C_0805_2012Metric"),
    "C3": ("Capacitor_SMD", "C_0805_2012Metric"), "C4": ("Capacitor_SMD", "C_0805_2012Metric"),
    "C5": ("Capacitor_SMD", "C_0805_2012Metric"),
    "J1": ("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"),
    "J2": ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"),
}
VALUES = {}

# placement (mm); board 96 x 75
P = {
    "U2": (12, 15, 0), "Q1": (28, 15, 0), "Q2": (50, 15, 0), "C1": (66, 15, 0),
    "U3": (12, 38, 0), "Q3": (28, 38, 0), "Q4": (50, 38, 0), "C2": (66, 38, 0),
    "U4": (12, 61, 0), "Q5": (28, 61, 0), "Q6": (50, 61, 0), "C3": (66, 61, 0),
    "C4": (12, 5, 0), "C5": (4, 15, 0), "J1": (4, 61, 0),
    "J2": (88, 38, 90),  # motor screw terminal, right edge, vertical
}
BW, BH = 96.0, 75.0

# DPAK (IRLR7843, TO-252-2): pad 1=Gate, 2=Drain(tab), 3=Source
FET_ALIASES = {"G": "1", "D": "2", "S": "3"}

root = ET.parse(NETXML).getroot()
for c in root.iter("comp"):
    VALUES[c.get("ref")] = c.findtext("value")
SIG = {}
for net in root.iter("net"):
    for n in net.iter("node"):
        SIG.setdefault(net.get("name"), []).append((n.get("ref"), n.get("pin")))

board = pcbnew.NewBoard(OUT)
fps, missing = {}, []
for ref, (lib, fpn) in FOOT.items():
    try:
        fp = pcbnew.FootprintLoad(f"{FP}/{lib}.pretty", fpn)
    except Exception as e:
        print(f"FAIL load {ref}: {e}"); missing.append(ref); continue
    if fp is None:
        missing.append(ref); continue
    fp.SetReference(ref); fp.SetValue(VALUES.get(ref, ""))
    x, y, rot = P.get(ref, (45, 38, 0))
    fp.SetPosition(V2(MM(x), MM(y)))
    if rot:
        fp.SetOrientationDegrees(rot)
    board.Add(fp); fps[ref] = fp
print(f"Loaded {len(fps)} footprints; missing: {missing}")

for netname in SIG:
    board.Add(pcbnew.NETINFO_ITEM(board, netname))

def find_pad(fp, ref, spec):
    want = (FET_ALIASES if ref.startswith("Q") else {}).get(spec, spec)
    for pad in fp.Pads():
        if str(pad.GetNumber()) == want or str(pad.GetName()) == want:
            return pad
    return None

unassigned = []
for netname, pins in SIG.items():
    net = board.FindNet(netname)
    for ref, spec in pins:
        fp = fps.get(ref)
        if not fp:
            continue
        pad = find_pad(fp, ref, spec)
        if pad is not None:
            pad.SetNet(net)
        else:
            unassigned.append(f"{ref}.{spec}->{netname}")
print(f"unassigned pads: {len(unassigned)} {unassigned[:6]}")

def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetStart(V2(MM(x1), MM(y1))); s.SetEnd(V2(MM(x2), MM(y2)))
    s.SetWidth(MM(0.15)); board.Add(s)
edge(0, 0, BW, 0); edge(BW, 0, BW, BH); edge(BW, BH, 0, BH); edge(0, BH, 0, 0)

board.Save(OUT)
print(f"\nSaved layout: {OUT}  ({BW}x{BH} mm, {len(fps)} footprints, {len(SIG)} nets, 0 tracks)")
