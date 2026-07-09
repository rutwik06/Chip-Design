"""Build lm7805_voltage_regulator.kicad_pcb FROM THE SCHEMATIC NETLIST (canonical derivation).

Parses lm7805_voltage_regulator.net.xml (kicadxml) -> components (footprints + values) +
nets come from the schematic, NOT hand-typed. Loads footprints by .pretty path, syncs nets
pad-by-pad (matching pad name to netlist pin number), places components (validated coords),
draws the 50x30 mm Edge.Cuts, saves.

Netlist pins are pad NUMBERS (U1: 1=IN, 2=GND, 3=OUT; caps: 1, 2), so name-matching maps
directly. No routing/pour/vias/mounting holes — placement + outline + netlist only.
"""
import xml.etree.ElementTree as ET
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/lm7805_voltage_regulator.kicad_pcb"
NET = "/home/boltzmann6/chip_design/chip_design/rutwik/lm7805_voltage_regulator.net.xml"
FPBASE = "/usr/share/kicad/footprints"
W, H = 50.0, 30.0

# placement coords (mm), keyed by reference.
# Signal flow left->right: C1 (input cap) -> U1 (regulator) -> C2 (output cap).
# Spacing clears the TO-220 courtyard (~x:[-2.71,7.79], y:[-4.1,2.2] at U1 origin).
POS = {
    "C1": (9.0, 15.0),
    "U1": (22.0, 15.0),
    "C2": (38.0, 15.0),
}

root = ET.parse(NET).getroot()
comps = root.findall(".//components/comp")
nets = root.findall(".//nets/net")

board = pcbnew.NewBoard(OUT)
fps = {}
for c in comps:
    ref = c.get("ref")
    val = c.findtext("value", "")
    fpf = c.findtext("footprint", "")
    assert fpf, f"{ref}: no footprint in netlist"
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

# sync nets from netlist
unresolved = []
for n in nets:
    name = n.get("name")
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    net = board.FindNet(name)
    for nd in n.findall("node"):
        ref, pin = nd.get("ref"), nd.get("pin")
        hit = False
        for p in fps[ref].Pads():
            if p.GetName() == pin:
                p.SetNet(net)
                hit = True
                break
        if not hit:
            unresolved.append(f"{ref}.{pin}")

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
print(f"footprints={len(fps)} (from netlist)  nets={len(nets)} (from netlist)")
print(f"board outline={W}x{H} mm")
print(f"unresolved pads={unresolved if unresolved else 'none'}")
