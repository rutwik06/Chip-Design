"""Add a GND copper pour on F.Cu and B.Cu to the routed LED blinker board."""
import pcbnew

PCB = "/home/boltzmann6/chip_design/chip_design/rutwik/led_blinker.kicad_pcb"
b = pcbnew.LoadBoard(PCB)
gnd = b.FindNet("GND")
assert gnd is not None, "GND net missing"

CORNERS = [(2.0, 2.0), (48.0, 2.0), (48.0, 33.0), (2.0, 33.0)]  # mm, inset from edge


def make_pour(layer, label):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    for (x, y) in CORNERS:
        z.AppendCorner(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), -1)
    for setter, val, nm in [
        ("SetLocalClearance", pcbnew.FromMM(0.25), "clearance"),
        ("SetMinThickness", pcbnew.FromMM(0.20), "minthickness"),
    ]:
        try:
            getattr(z, setter)(val)
        except Exception as e:
            print(f"  {label} {nm} skip: {e}")
    try:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    except Exception:
        pass
    b.Add(z)
    print(f"  pour {label}: {z.GetNumCorners()} corners")
    return z


make_pour(pcbnew.F_Cu, "F.Cu")
make_pour(pcbnew.B_Cu, "B.Cu")

filler = pcbnew.ZONE_FILLER(b)
ok = filler.Fill(list(b.Zones()))
print("zone fill ok:", ok)

b.Save(PCB)
print("Saved with GND pours:", PCB)
