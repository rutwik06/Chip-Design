"""Add GND stitching vias so the B.Cu ground pour connects to the GND net.

All signal tracks are on F.Cu (0 vias from Freerouting), so the B.Cu GND pour was
floating (isolated_copper DRC). These vias tie both pours to GND.
"""
import pcbnew

PCB = "/home/boltzmann6/chip_design/chip_design/rutwik/led_blinker.kicad_pcb"
b = pcbnew.LoadBoard(PCB)
gnd = b.FindNet("GND")

# Corner positions well clear of components (components span ~8-43 x, 8-26 y)
VIA_PTS = [(5.0, 5.0), (5.0, 30.0), (45.0, 5.0), (45.0, 30.0)]

for (x, y) in VIA_PTS:
    v = pcbnew.PCB_VIA(b)
    v.SetNet(gnd)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetDrill(pcbnew.FromMM(0.3))
    v.SetWidth(pcbnew.FromMM(0.6))
    b.Add(v)
    print(f"  GND via @ ({x},{y})")

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(list(b.Zones()))
b.Save(PCB)
print("Saved with stitching vias")
