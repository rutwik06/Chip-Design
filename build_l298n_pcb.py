#!/usr/bin/env python3
"""Build an L298N motor-driver PCB layout from the KiCad XML netlist.

Layout-only: footprints, net assignments, and board outline. Routing is left
unrouted for a later autoroute/manual routing pass.
"""
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
NETXML = HERE / "l298n_motor_driver.net.xml"
OUT = HERE / "l298n_motor_driver.kicad_pcb"
FPBASE = Path("/usr/share/kicad/footprints")

MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I
BOARD_W_MM = 160.0
BOARD_H_MM = 115.0

PLACEMENT = {
    "J1": (10.0, 18.0, 90),
    "J6": (10.0, 38.0, 90),
    "J2": (12.0, 66.0, 90),
    "J5": (12.0, 88.0, 90),
    "U1": (67.0, 52.0, 0),
    "J3": (142.0, 35.0, 90),
    "J4": (142.0, 76.0, 90),
    "C1": (31.0, 18.0, 0),
    "C2": (51.0, 18.0, 0),
    "C3": (33.0, 38.0, 0),
    "R1": (49.0, 95.0, 0),
    "R2": (49.0, 106.0, 0),
    "R3": (31.0, 61.0, 90),
    "R4": (42.0, 61.0, 90),
    "R5": (53.0, 61.0, 90),
    "R6": (31.0, 83.0, 90),
    "R7": (42.0, 83.0, 90),
    "R8": (53.0, 83.0, 90),
    "D1": (94.0, 15.0, 0),
    "D2": (94.0, 24.0, 0),
    "D3": (94.0, 35.0, 0),
    "D4": (94.0, 44.0, 0),
    "D5": (94.0, 62.0, 0),
    "D6": (94.0, 71.0, 0),
    "D7": (94.0, 82.0, 0),
    "D8": (94.0, 91.0, 0),
}

NET_CLASSES = {
    "VMOTOR": 1.0,
    "+5V_LOGIC": 0.35,
    "GND": 0.8,
    "OUT1": 1.0,
    "OUT2": 1.0,
    "OUT3": 1.0,
    "OUT4": 1.0,
    "SENSE_A": 0.8,
    "SENSE_B": 0.8,
}


def load_netlist() -> tuple[list[dict], list[ET.Element]]:
    root = ET.parse(NETXML).getroot()
    components = []
    for comp in root.findall(".//components/comp"):
        ref = comp.get("ref")
        footprint = comp.findtext("footprint", "")
        if not footprint:
            continue
        components.append(
            {
                "ref": ref,
                "value": comp.findtext("value", ""),
                "footprint": footprint,
            }
        )
    return components, root.findall(".//nets/net")


def load_footprint(component: dict) -> pcbnew.FOOTPRINT:
    lib, name = component["footprint"].split(":", 1)
    footprint = pcbnew.FootprintLoad(str(FPBASE / f"{lib}.pretty"), name)
    if footprint is None:
        raise RuntimeError(f"failed to load footprint {component['footprint']} for {component['ref']}")
    footprint.SetReference(component["ref"])
    footprint.SetValue(component["value"])
    footprint.SetFPID(pcbnew.LIB_ID(lib, name))
    x, y, rot = PLACEMENT[component["ref"]]
    footprint.SetPosition(V2(MM(x), MM(y)))
    if rot:
        footprint.SetOrientationDegrees(rot)
    return footprint


def add_edge(board: pcbnew.BOARD, x1: float, y1: float, x2: float, y2: float) -> None:
    shape = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetStart(V2(MM(x1), MM(y1)))
    shape.SetEnd(V2(MM(x2), MM(y2)))
    shape.SetWidth(MM(0.15))
    board.Add(shape)


def apply_design_rules(board: pcbnew.BOARD) -> None:
    rules = board.GetDesignSettings()
    rules.SetCopperLayerCount(2)
    rules.m_TrackMinWidth = MM(0.25)
    rules.m_ViasMinSize = MM(0.8)
    rules.m_MinClearance = MM(0.25)


def sync_nets(board: pcbnew.BOARD, footprints: dict[str, pcbnew.FOOTPRINT], nets: list[ET.Element]) -> list[str]:
    unassigned = []
    for net_el in nets:
        name = net_el.get("name")
        board.Add(pcbnew.NETINFO_ITEM(board, name))
    for net_el in nets:
        name = net_el.get("name")
        net = board.FindNet(name)
        for node in net_el.findall("node"):
            ref = node.get("ref")
            pin = node.get("pin")
            footprint = footprints.get(ref)
            if footprint is None:
                continue
            pad = next((p for p in footprint.Pads() if p.GetName() == pin or p.GetNumber() == pin), None)
            if pad is None:
                unassigned.append(f"{ref}.{pin}->{name}")
                continue
            pad.SetNet(net)
    return unassigned


def main() -> None:
    components, nets = load_netlist()
    missing_placement = [c["ref"] for c in components if c["ref"] not in PLACEMENT]
    if missing_placement:
        raise RuntimeError(f"missing placement for: {missing_placement}")

    board = pcbnew.NewBoard(str(OUT))
    footprints = {}
    for component in components:
        footprint = load_footprint(component)
        board.Add(footprint)
        footprints[component["ref"]] = footprint

    unassigned = sync_nets(board, footprints, nets)
    apply_design_rules(board)

    add_edge(board, 0, 0, BOARD_W_MM, 0)
    add_edge(board, BOARD_W_MM, 0, BOARD_W_MM, BOARD_H_MM)
    add_edge(board, BOARD_W_MM, BOARD_H_MM, 0, BOARD_H_MM)
    add_edge(board, 0, BOARD_H_MM, 0, 0)

    pcbnew.SaveBoard(str(OUT), board)
    print(f"WROTE {OUT}")
    print(f"board={BOARD_W_MM}x{BOARD_H_MM}mm components={len(footprints)} nets={len(nets)}")
    print(f"unassigned pads={unassigned if unassigned else 'none'}")


if __name__ == "__main__":
    main()
