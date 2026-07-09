"""Build bjt_astable_multivibrator.kicad_pcb FROM THE SCHEMATIC NETLIST (netlist-driven).

Parses bjt_astable_multivibrator.net.xml (kicadxml) -> components (footprints + values) +
nets come from the schematic. Loads footprints by .pretty path, places each at a validated
coordinate, syncs nets pad-by-pad (matching pad name to netlist pin), draws the Edge.Cuts
rectangle, saves.

SCOPE (per CLAUDE.md): placement + board outline + netlist ONLY. No routing, pour, vias,
or mounting holes.

Pin map: the schematic's Device:Q_NPN uses pin NUMBERS B/C/E, but the 2N3904 TO-92_Inline
footprint has pads 1/2/3. KiCad Transistor_BJT:2N3904 (extends Q_NPN_EBC) defines
pad1=E, pad2=B, pad3=C — so map E->1, B->2, C->3. Resistors/caps use pin numbers 1/2 directly.
"""
import xml.etree.ElementTree as ET
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/bjt_astable_multivibrator.kicad_pcb"
NET = "/home/boltzmann6/chip_design/chip_design/rutwik/bjt_astable_multivibrator.net.xml"
FPBASE = "/usr/share/kicad/footprints"
W, H = 55.0, 32.0  # board outline (mm)

# placement (mm), keyed by reference — mirrors the two-half symmetry of the schematic
POS = {
    "R3": (9.0, 7.0),    # 47k base resistor (Q1)
    "R1": (18.0, 7.0),   # 1k collector resistor (Q1)
    "R2": (37.0, 7.0),   # 1k collector resistor (Q2)
    "R4": (46.0, 7.0),   # 47k base resistor (Q2)
    "Q1": (18.0, 17.0),  # 2N3904 NPN (left)
    "Q2": (37.0, 17.0),  # 2N3904 NPN (right)
    "C1": (24.0, 24.0),  # 10uF cross-coupling (Q1.C -> Q2.B)
    "C2": (31.0, 24.0),  # 10uF cross-coupling (Q2.C -> Q1.B)
}

# 2N3904 TO-92_Inline pinout (from KiCad Q_NPN_EBC base symbol): pad1=E, pad2=B, pad3=C
TRANSISTOR_PINMAP = {"E": "1", "B": "2", "C": "3"}

root = ET.parse(NET).getroot()
comps = root.findall(".//components/comp")
nets = root.findall(".//nets/net")

board = pcbnew.NewBoard(OUT)
fps = {}
skipped = []
for c in comps:
    ref = c.get("ref")
    val = c.findtext("value", "")
    fpf = c.findtext("footprint", "").strip()
    if not fpf:
        skipped.append(ref)
        continue
    lib, fp = fpf.split(":", 1)
    f = pcbnew.FootprintLoad(f"{FPBASE}/{lib}.pretty", fp)
    assert f is not None, f"failed to load {fpf}"
    f.SetReference(ref)
    f.SetValue(val)
    f.SetFPID(pcbnew.LIB_ID(lib, fp))
    x, y = POS[ref]
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    board.Add(f)
    fps[ref] = f

# sync nets from netlist, pad-by-pad
unresolved = []
for n in nets:
    name = n.get("name")
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    net = board.FindNet(name)
    for nd in n.findall("node"):
        ref, pin = nd.get("ref"), nd.get("pin")
        # translate logical pin -> footprint pad name
        if ref.startswith("Q"):
            pin = TRANSISTOR_PINMAP.get(pin, pin)
        hit = False
        for p in fps[ref].Pads():
            if p.GetName() == pin:
                p.SetNet(net)
                hit = True
                break
        if not hit:
            unresolved.append(f"{ref}.{nd.get('pin')}(->pad {pin})")

def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    s.SetWidth(pcbnew.FromMM(0.15))
    board.Add(s)

edge(0, 0, W, 0)
edge(W, 0, W, H)
edge(W, H, 0, H)
edge(0, H, 0, 0)

pcbnew.SaveBoard(OUT, board)
print(f"WROTE {OUT}")
print(f"footprints placed={len(fps)}  nets={len(nets)}  skipped(no fp)={skipped or 'none'}")
print(f"unresolved pads={unresolved if unresolved else 'none'}")
