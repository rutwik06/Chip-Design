"""Post-route: add GND copper pour (B.Cu ground plane) + GND stitching vias,
then save. Pour is tied to GND via through-hole GND pads (C1, Q1) so it is not
isolated; stitching vias additionally bridge F.Cu<->B.Cu for SMD GND pads.
"""
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/flyback_converter.kicad_pcb"
BW, BH = 85.0, 60.0
MARGIN = 2.5  # pour margin inside Edge.Cuts


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def main():
    board = pcbnew.LoadBoard(OUT)
    gnd = board.FindNet("GND")
    assert gnd is not None, "GND net not found"

    # --- GND copper pour on B.Cu (solid bottom ground plane) ---
    z = pcbnew.ZONE(board)
    z.SetLayer(pcbnew.B_Cu)
    z.SetNet(gnd)
    for cx, cy in [(MARGIN, MARGIN), (BW - MARGIN, MARGIN),
                   (BW - MARGIN, BH - MARGIN), (MARGIN, BH - MARGIN)]:
        z.AppendCorner(mm(cx, cy), -1)  # -1 holeIdx required in KiCad 9
    board.Add(z)

    # --- GND stitching vias (tie F.Cu SMD GND pads to the B.Cu plane) ---
    via_spots = [(14.0, 34.0), (24.0, 34.0), (38.0, 40.0), (14.0, 48.0)]
    for vx, vy in via_spots:
        v = pcbnew.PCB_VIA(board)
        v.SetNet(gnd)
        v.SetPosition(mm(vx, vy))
        v.SetLayer(pcbnew.B_Cu)  # top-most via layer
        v.SetTopLayer(pcbnew.F_Cu)
        v.SetBottomLayer(pcbnew.B_Cu)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetDrill(pcbnew.FromMM(0.4))
        v.SetWidth(pcbnew.FromMM(0.8))
        board.Add(v)

    # --- fill zones ---
    filler = pcbnew.ZONE_FILLER(board)
    ok = filler.Fill(list(board.Zones()))
    print("zone fill ok:", bool(ok) if ok is not None else "n/a")

    board.Save(OUT)
    print("WROTE:", OUT)
    print("zones:", len(list(board.Zones())), "vias:", len(list(board.GetVias())))


if __name__ == "__main__":
    main()
