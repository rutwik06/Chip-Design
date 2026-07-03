"""Build the Arduino MKR CAN Shield PCB (.kicad_pcb) via pcbnew Python.

Scope: placement + Edge.Cuts outline + netlist ONLY. NO routing, pour, vias, holes.
Board outline = MKR form factor 61.5 x 25 mm. Footprints loaded by .pretty path
(dodges the corrupted global fp-lib-table). Netlist from mkr_can_shield.kicad_sch.

Diode pads are 1,2 but net pins are A,K -> alias {K:1, A:2}.
Headers' footprint origin = pad 1 (corner); SMD parts' origin = center.
"""
import pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.kicad_pcb"
FPBASE = "/usr/share/kicad/footprints"
W, H = 61.5, 25.0  # MKR board outline (mm)

# ref, lib(nickname), footprint, value, x(mm), y(mm)  [x,y = footprint ORIGIN position]
COMPONENTS = [
    ("J1", "Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "MKR_Host",  4.0,  4.5),
    ("J2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "CAN_Bus",  58.0, 9.0),
    ("U1", "Package_SO",      "SOIC-18W_7.5x11.6mm_P1.27mm",  "MCP2515",  16.0, 13.0),
    ("U2", "Package_SO",      "SOIC-8_3.9x4.9mm_P1.27mm",     "TJA1049",  33.0, 13.0),
    ("Y1", "Crystal",         "Crystal_SMD_5032-2Pin_5.0x3.2mm", "16MHz",  46.0,  4.5),
    ("C3", "Capacitor_SMD",   "C_0603_1608Metric", "100n",    24.0,  8.0),
    ("C4", "Capacitor_SMD",   "C_0603_1608Metric", "100n",    38.0,  9.0),
    ("C5", "Capacitor_SMD",   "C_0603_1608Metric", "100n",    37.0, 18.0),
    ("R1", "Resistor_SMD",    "R_0603_1608Metric", "10k2",    27.0, 19.0),
    ("R2", "Resistor_SMD",    "R_0603_1608Metric", "10k2",     8.0, 22.0),
    ("R3", "Resistor_SMD",    "R_0603_1608Metric", "10k2",     8.0, 18.0),
    ("R4", "Resistor_SMD",    "R_0603_1608Metric", "120",     42.0, 19.0),
    ("D1", "Diode_SMD",       "D_0402_1005Metric", "PESD0402",50.0,  9.0),
    ("D2", "Diode_SMD",       "D_0402_1005Metric", "PESD0402",50.0, 11.0),
]

NETS = {
    "+5V":    [("J1","1"),("U2","3"),("C4","1"),("J2","4")],
    "+3V3":   [("J1","2"),("U1","18"),("U2","5"),("C3","1"),("C5","1"),("R1","1"),("R2","1"),("R3","1")],
    "GND":    [("J1","3"),("C3","2"),("C4","2"),("C5","2"),("U1","9"),("U2","2"),("D1","A"),("D2","A"),("J2","3")],
    "SCK":    [("J1","4"),("U1","13")],
    "MISO":   [("J1","5"),("U1","15")],
    "MOSI":   [("J1","6"),("U1","14")],
    "CS":     [("J1","7"),("U1","16")],
    "INT":    [("J1","8"),("U1","12"),("R3","2")],
    "TX_CAN": [("U1","1"),("U2","1")],
    "RX_CAN": [("U1","2"),("U2","4")],
    "OSC1":   [("U1","8"),("Y1","1")],
    "OSC2":   [("U1","7"),("Y1","2")],
    "CANH":   [("U2","7"),("R4","1"),("D1","K"),("J2","1")],
    "CANL":   [("U2","6"),("R4","2"),("D2","K"),("J2","2")],
    "nRESET": [("U1","17"),("R2","2")],
    "STB":    [("U2","8"),("R1","2")],
}

def pad_name(pin):
    return {"A": "2", "K": "1"}.get(pin, pin)

board = pcbnew.NewBoard(OUT)
fps = {}
for ref, lib, fp, val, x, y in COMPONENTS:
    f = pcbnew.FootprintLoad(f"{FPBASE}/{lib}.pretty", fp)
    if f is None:
        raise SystemExit(f"FAILED to load {lib}:{fp}")
    f.SetReference(ref)
    f.SetValue(val)
    f.SetFPID(pcbnew.LIB_ID(lib, fp))      # proper lib_id for sch<->pcb parity
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    board.Add(f)
    fps[ref] = f

# sync nets
unresolved = []
for netname, conns in NETS.items():
    ni = pcbnew.NETINFO_ITEM(board, netname)
    board.Add(ni)
    net = board.FindNet(netname)
    for ref, pin in conns:
        pname = pad_name(pin)
        hit = False
        for p in fps[ref].Pads():
            if p.GetName() == pname:
                p.SetNet(net); hit = True; break
        if not hit:
            unresolved.append(f"{ref}.{pin}(->{pname})")

# Edge.Cuts outline rectangle
def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    s.SetWidth(pcbnew.FromMM(0.15))
    board.Add(s)
edge(0, 0, W, 0); edge(W, 0, W, H); edge(W, H, 0, H); edge(0, H, 0, 0)

pcbnew.SaveBoard(OUT, board)
print(f"WROTE {OUT}")
print(f"footprints={len(fps)}  nets={len(NETS)}")
print(f"unresolved pads={unresolved if unresolved else 'none'}")
