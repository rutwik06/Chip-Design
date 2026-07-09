"""Build tp4056_battery_charger.kicad_pcb FROM THE SCHEMATIC NETLIST (canonical derivation).

Parses tp4056_battery_charger.net.xml (kicadxml) -> components (footprints + values) +
nets come from the schematic, NOT hand-typed. Loads footprints by .pretty path, syncs nets
pad-by-pad (matching pad name to netlist pin number), places components (validated coords),
draws the 62x42 mm Edge.Cuts, saves.

Netlist pins are pad NUMBERS (U1: 1=TEMP,2=PROG,3=GND,4=VCC,5=BAT,6=STDBY,7=CHRG,8=CE,
9=EPAD; LED: 1=K cathode, 2=A anode; passives/headers: 1,2), so name-matching maps directly.
No routing/pour/vias/mounting holes — placement + outline + netlist only.
"""
import xml.etree.ElementTree as ET
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger.kicad_pcb"
NET = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger.net.xml"
FPBASE = "/usr/share/kicad/footprints"
W, H = 62.0, 42.0

# placement coords (mm), keyed by reference.
# Signal flow left->right: J1 (USB in) -> C1 (in cap) -> U1 (TP4056) -> C2 (out cap) -> J2 (battery).
# U1 HSOP-8 pins: VCC(4) top-left, BAT(5) top-right, PROG(2) bottom-left, CHRG(7)/STDBY(6) right.
# So C1 sits upper-left of U1 (near VCC), C2 upper-right (near BAT), R3 lower-left (near PROG),
# and the two status-LED chains (R1/D1 red, R2/D2 green) sit below U1 on the right (near CHRG/STDBY).
POS = {
    "J1": (5.0, 14.0),    # USB 5V input header
    "C1": (17.0, 14.0),   # input decoupling (VCC)
    "U1": (30.0, 19.0),   # TP4056
    "C2": (43.0, 14.0),   # output decoupling (BAT)
    "J2": (56.0, 14.0),   # battery header
    "R3": (22.0, 28.0),   # PROG resistor
    "R1": (40.0, 26.0),   # CHRG LED resistor
    "D1": (46.0, 26.0),   # RED LED (charging)
    "R2": (40.0, 33.0),   # STDBY LED resistor
    "D2": (46.0, 33.0),   # GREEN LED (charge complete)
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

# sync nets from netlist, pad-by-pad (pad name == netlist pin number)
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
print(f"unresolved pads={unresolved if unresolved else 'none'}")
