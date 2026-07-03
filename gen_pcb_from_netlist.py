"""Build mkr_can_shield.kicad_pcb FROM THE SCHEMATIC NETLIST (canonical derivation).

Parses mkr_can_shield.net (kicadxml) -> components (footprints + values) + nets come from
the schematic, NOT hand-typed. Loads footprints by .pretty path, syncs nets pad-by-pad,
places components (validated coords), draws the 61.5x25 mm MKR Edge.Cuts, saves.

No hand-typed NETS dict — this is netlist-driven. Pin specs in the netlist are pad NUMBERS
(verified), so no diode aliasing needed.
"""
import xml.etree.ElementTree as ET
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.kicad_pcb"
NET = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.net"
FPBASE = "/usr/share/kicad/footprints"
W, H = 61.5, 25.0

# placement coords (validated: 0 courtyard errors) — keyed by reference
POS = {
    "J1": (4.0, 4.5), "J2": (58.0, 9.0),
    "U1": (16.0, 13.0), "U2": (33.0, 13.0),
    "Y1": (46.0, 4.5),
    "C3": (24.0, 8.0), "C4": (38.0, 9.0), "C5": (37.0, 18.0),
    "R1": (27.0, 19.0), "R2": (8.0, 22.0), "R3": (8.0, 18.0), "R4": (42.0, 19.0),
    "D1": (50.0, 9.0), "D2": (50.0, 11.0),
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
    f.SetReference(ref); f.SetValue(val)
    f.SetFPID(pcbnew.LIB_ID(lib, fp))
    x, y = POS[ref]
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    board.Add(f); fps[ref] = f

# sync nets from netlist
unresolved = []
for n in nets:
    name = n.get("name")
    ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni)
    net = board.FindNet(name)
    for nd in n.findall("node"):
        ref, pin = nd.get("ref"), nd.get("pin")
        hit = False
        for p in fps[ref].Pads():
            if p.GetName() == pin:
                p.SetNet(net); hit = True; break
        if not hit:
            unresolved.append(f"{ref}.{pin}")

def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    s.SetWidth(pcbnew.FromMM(0.15)); board.Add(s)
edge(0, 0, W, 0); edge(W, 0, W, H); edge(W, H, 0, H); edge(0, H, 0, 0)

pcbnew.SaveBoard(OUT, board)
print(f"WROTE {OUT}")
print(f"footprints={len(fps)} (from netlist)  nets={len(nets)} (from netlist)")
print(f"unresolved pads={unresolved if unresolved else 'none'}")
