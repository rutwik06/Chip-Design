#!/usr/bin/env python3
"""Autoroute the UNO-R3-USB-C board, add a B.Cu GND pour + stitching vias, save."""
import sys, os, pcbnew
sys.path.insert(0, "/home/boltzmann6/chip_design/chip_design/layout_generation/multi_agent")
from freerouter import run_freerouting

OUT_DIR = "/home/boltzmann6/chip_design/chip_design/rutwik"
PREFIX = "arduino_uno_r3_usbc"
PCB = f"{OUT_DIR}/{PREFIX}.kicad_pcb"
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I
BW, BH = 75.0, 54.0

# 1) autoroute
ok = run_freerouting(OUT_DIR, PREFIX, passes=12, threads=4)
print("routing ok:", ok)

# 2) reload routed board, add B.Cu GND pour + stitching vias
board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet("GND")

zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(gnd)
m = 0.6
for c in [(m, m), (BW - m, m), (BW - m, BH - m), (m, BH - m)]:
    zone.AppendCorner(V2(MM(c[0]), MM(c[1])), -1)
zone.SetAssignedPriority(0)
board.Add(zone)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(list(board.Zones()))
print("GND pour added on B.Cu.")

# stitching vias at SMD GND pads (tie F.Cu ground to B.Cu pour)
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
print(f"Added {n} GND stitching vias.")

# re-fill zones after adding vias
filler2 = pcbnew.ZONE_FILLER(board)
filler2.Fill(list(board.Zones()))
board.Save(PCB)
print(f"Saved routed board {PCB}")
