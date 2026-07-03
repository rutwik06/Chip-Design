#!/usr/bin/env python3
"""After routing: add B.Cu GND pour + stitching vias at SMD GND pads, refill, save."""
import pcbnew
PCB = "/home/boltzmann6/chip_design/chip_design/rutwik/arduino_uno_r3_usbc.kicad_pcb"
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I
BW, BH = 100.0, 80.0

board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet("GND")
assert gnd is not None, "no GND net"

# remove any existing zones (idempotent)
for z in list(board.Zones()):
    board.Remove(z)

zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(gnd)
m = 0.5
for c in [(m, m), (BW - m, m), (BW - m, BH - m), (m, BH - m)]:
    zone.AppendCorner(V2(MM(c[0]), MM(c[1])), -1)
zone.SetAssignedPriority(0)
board.Add(zone)

# stitching vias at every SMD GND pad (tie F.Cu ground to B.Cu pour)
n = 0
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNet() == gnd and pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            v = pcbnew.PCB_VIA(board)
            v.SetNet(gnd)
            v.SetPosition(pad.GetPosition())
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetDrill(MM(0.3))
            v.SetWidth(MM(0.6))
            board.Add(v)
            n += 1
print(f"stitching vias: {n}")

filler = pcbnew.ZONE_FILLER(board)
ok = filler.Fill(list(board.Zones()))
print("zone fill ok:", ok)
pcbnew.SaveBoard(PCB, board)
print(f"Saved {PCB}")
