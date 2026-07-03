#!/usr/bin/env python3
"""Build a 2-layer .kicad_pcb for the Arduino UNO R3 (USB-C) from the netlist.

Reuses the verified netlist; loads KiCad footprints by directory path, syncs
nets pad-by-pad, places components functionally, draws Edge.Cuts, and saves.
Routing + GND pour + DRC are done afterwards by route_pcb.py.
"""
import sys, pcbnew

OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/arduino_uno_r3_usbc.kicad_pcb"
FP = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I

# ----------------------------- netlist (verified) -----------------------------
SIG = {}
def S(name, *pins):
    for p in pins:
        if p is not None:
            SIG.setdefault(name, []).append(p)

S("VBUS",   ("J1","A4"),("J1","A9"),("J1","B4"),("J1","B9"),("F1","1"))
S("USBVCC", ("F1","2"),("U1","31"),("C1","1"),("D2","A"))
S("BARREL", ("J2","1"),("D1","A"))
S("VIN",    ("D1","K"),("U4","3"),("C13","1"),("J3","8"))
S("GND",    ("J1","A1"),("J1","A12"),("J1","B1"),("J1","B12"),("J1","S1"),
             ("J2","2"),("J3","1"),("J3","6"),("J3","7"),
             ("U1","3"),("U1","33"),("U1","28"),("U2","8"),("U2","22"),
             ("U4","1"),("U5","2"),
             ("C1","2"),("C2","2"),("C3","2"),("C4","2"),("C5","2"),("C6","2"),
             ("C7","2"),("C8","2"),("C9","2"),("C10","2"),("C11","2"),
             ("C13","2"),("C14","2"),("C15","2"),("C16","2"),
             ("R1","2"),("R2","2"),("R6","2"),
             ("LED3","K"),("LED4","K"),("SW1","2"),
             ("J6","7"),("J7","6"),("J8","6"))
S("+5V",    ("U1","4"),("U1","32"),("U2","7"),("U2","20"),("U4","2"),("U5","1"),("U5","3"),
             ("C5","1"),("C6","1"),("C9","1"),("C10","1"),("C14","1"),
             ("R5","2"),("R7","2"),("LED1","A"),("LED2","A"),("R13","1"),("D2","K"),
             ("J3","2"),("J3","5"),("J7","2"),("J8","2"))
S("+3V3",   ("U5","5"),("C15","1"),("J3","4"))
S("D_P", ("J1","A6"),("J1","B6"),("U1","29"))
S("D_N", ("J1","A7"),("J1","B7"),("U1","30"))
S("CC1", ("J1","A5"),("R1","1"));   S("CC2", ("J1","B5"),("R2","1"))
S("XTAL1_16", ("U1","1"),("Y2","1"),("C2","1")); S("XTAL2_16", ("U1","2"),("Y2","2"),("C3","1"))
S("UCAP", ("U1","27"),("C4","1"))
S("D0_RX", ("U2","2"),("U1","9"),("J5","1"));  S("D1_TX", ("U2","3"),("U1","8"),("J5","2"))
S("TXLED_K", ("LED1","K"),("R3","1"));  S("U1_TXLED", ("R3","2"),("U1","11"))
S("RXLED_K", ("LED2","K"),("R4","1"));  S("U1_RXLED", ("R4","2"),("U1","10"))
S("DTR", ("U1","13"),("C12","2"),("R6","1"))
S("RESET_328", ("U2","1"),("C12","1"),("R5","1"),("SW1","1"),("J7","5"),("J3","3"))
S("RESET_16U2",("U1","24"),("R7","1"),("J8","5"))
S("U1_SCK", ("U1","15"),("J8","3"));  S("U1_MOSI",("U1","16"),("J8","4"));  S("U1_MISO",("U1","17"),("J8","1"))
S("XTAL1_328",("U2","9"),("Y1","1"),("C7","1")); S("XTAL2_328",("U2","10"),("Y1","2"),("C8","1"))
S("AREF",("U2","21"),("C11","1"),("J6","8"))
S("D2_",("U2","4"),("J5","3")); S("D3_",("U2","5"),("J5","4")); S("D4_",("U2","6"),("J5","5"))
S("D5_",("U2","11"),("J5","6")); S("D6_",("U2","12"),("J5","7")); S("D7_",("U2","13"),("J5","8"))
S("D8_",("U2","14"),("J6","1")); S("D9_",("U2","15"),("J6","2")); S("D10_",("U2","16"),("J6","3"))
S("MOSI_D11",("U2","17"),("J6","4"),("J7","4")); S("MISO_D12",("U2","18"),("J6","5"),("J7","1"))
S("SCK_D13",("U2","19"),("J6","6"),("J7","3"),("R8","1"))
S("SDA",("U2","27"),("J4","5"),("J6","9")); S("SCL",("U2","28"),("J4","6"),("J6","10"))
S("A0",("U2","23"),("J4","1")); S("A1_",("U2","24"),("J4","2")); S("A2_",("U2","25"),("J4","3")); S("A3_",("U2","26"),("J4","4"))
S("LLED_A",("R8","2"),("LED3","A")); S("PWRLED_A",("R13","2"),("LED4","A"))
S("LP_BP",("U5","4"),("C16","1"))

# ----------------------------- footprints (lib:footprint) -----------------------------
FOOT = {
    "J1": ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    "J2": ("Connector_BarrelJack", "BarrelJack_Horizontal"),
    "J3": ("Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical"),
    "J4": ("Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical"),
    "J5": ("Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical"),
    "J6": ("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical"),
    "J7": ("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical"),
    "J8": ("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical"),
    "F1": ("Fuse", "Fuse_1206_3216Metric"),
    "U1": ("Package_DFN_QFN", "QFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm"),
    "U2": ("Package_DIP", "DIP-28_W7.62mm"),
    "U4": ("Package_TO_SOT_SMD", "SOT-223-3_TabPin2"),
    "U5": ("Package_TO_SOT_SMD", "SOT-23-5"),
    "Y1": ("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    "Y2": ("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    "D1": ("Diode_SMD", "D_0805_2012Metric"),
    "D2": ("Diode_SMD", "D_0805_2012Metric"),
    "LED1": ("LED_SMD", "LED_0805_2012Metric"), "LED2": ("LED_SMD", "LED_0805_2012Metric"),
    "LED3": ("LED_SMD", "LED_0805_2012Metric"), "LED4": ("LED_SMD", "LED_0805_2012Metric"),
    "SW1": ("Button_Switch_THT", "SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243"),
}
for r in ["R1","R2","R3","R4","R5","R6","R7","R8","R13"]:
    FOOT[r] = ("Resistor_SMD", "R_0805_2012Metric")
for r in ["C1","C2","C3","C4","C5","C6","C7","C8","C9","C10","C11","C12","C13","C14","C15","C16"]:
    FOOT[r] = ("Capacitor_SMD", "C_0805_2012Metric")

# ----------------------------- placement (mm) -----------------------------
# board 100 x 80 mm. pcbnew coords: origin top-left, x right, y down.
P = {
    # USB-C + 16U2 cluster (left)
    "J1": (10, 20, 90), "J2": (10, 40, 0),   "F1": (20, 14, 0),
    "R1": (24, 20, 0),  "R2": (24, 24, 0),   "C1": (30, 14, 0),
    "U1": (30, 32, 0),  "Y2": (40, 24, 0),   "C2": (44, 20, 90), "C3": (46, 20, 90),
    "C4": (38, 40, 0),  "C5": (22, 32, 0),   "C6": (22, 36, 0),
    "R7": (40, 32, 0),
    "LED1": (40, 38, 0),"R3": (44, 38, 0),   "LED2": (40, 42, 0),"R4": (44, 42, 0),
    "J8": (14, 52, 0),
    # 328P cluster (center)
    "U2": (58, 30, 0),  "Y1": (74, 22, 0),   "C7": (78, 18, 90), "C8": (80, 18, 90),
    "C9": (68, 22, 0),  "C10": (64, 22, 0),  "C11": (50, 22, 0),
    "SW1": (44, 10, 0), "R5": (58, 16, 0),   "C12": (48, 30, 0), "R6": (48, 34, 0),
    "R8": (74, 12, 0),  "LED3": (78, 12, 0), "LED4": (92, 12, 0),"R13": (88, 12, 0),
    # power cluster (bottom-left)
    "D1": (20, 50, 90), "D2": (50, 48, 0),
    "U4": (36, 60, 0),  "C13": (28, 56, 0),  "C14": (44, 56, 0),
    "U5": (36, 70, 0),  "C15": (44, 66, 0),  "C16": (28, 66, 0),
    # headers (THT, near edges)
    "J3": (16, 6, 0),   "J4": (90, 6, 0),
    "J5": (16, 74, 180),"J6": (44, 74, 180), "J7": (84, 70, 0),
}
BW, BH = 100.0, 80.0  # board width/height mm

# ----------------------------- build -----------------------------
board = pcbnew.NewBoard(OUT)
footprints = {}
missing = []
for ref, (lib, fpn) in FOOT.items():
    try:
        fp = pcbnew.FootprintLoad(f"{FP}/{lib}.pretty", fpn)
    except Exception as e:
        print(f"FAIL load {ref} {lib}:{fpn}: {e}"); missing.append(ref); continue
    fp.SetReference(ref)
    x, y, rot = P.get(ref, (40, 40, 0))
    fp.SetPosition(V2(MM(x), MM(y)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    footprints[ref] = fp
print(f"Loaded {len(footprints)} footprints; missing: {missing}")

# create nets
for netname in SIG:
    ni = pcbnew.NETINFO_ITEM(board, netname)
    board.Add(ni)

# assign pads to nets
ALIASES = {"A": "2", "K": "1"}  # diode/LED footprints: pad 1=K, pad 2=A
def find_pad(fp, spec):
    for pad in fp.Pads():
        if str(pad.GetNumber()) == spec or str(pad.GetName()) == spec:
            return pad
    a = ALIASES.get(spec)
    if a:
        for pad in fp.Pads():
            if str(pad.GetNumber()) == a:
                return pad
    return None

unmatched = []
for netname, pins in SIG.items():
    net = board.FindNet(netname)
    for (ref, spec) in pins:
        fp = footprints.get(ref)
        if not fp:
            continue
        pad = find_pad(fp, spec)
        if pad is None:
            unmatched.append((ref, spec, netname))
        else:
            pad.SetNet(net)
print(f"Unmatched pads: {len(unmatched)}")
for u in unmatched[:30]:
    print("   ", u)

# Edge.Cuts outline
corners = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
for i in range(4):
    x1, y1 = corners[i]; x2, y2 = corners[(i + 1) % 4]
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V2(MM(x1), MM(y1))); s.SetEnd(V2(MM(x2), MM(y2)))
    s.SetWidth(MM(0.2))
    board.Add(s)

board.Save(OUT)
print(f"Saved {OUT}")
