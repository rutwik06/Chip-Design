#!/usr/bin/env python3
"""Autoroute the L298N motor-driver PCB with FreeRouting."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
PCB = HERE / "l298n_motor_driver.kicad_pcb"
UNROUTED = HERE / "l298n_motor_driver_unrouted.kicad_pcb"
ROUTED = HERE / "l298n_motor_driver_routed.kicad_pcb"
DSN = HERE / "l298n_motor_driver.dsn"
SES = HERE / "l298n_motor_driver.ses"
JAR = Path(os.environ.get("FREEROUTING_JAR", "/home/boltzmann6/.kicad-mcp/freerouting.jar"))
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I

MAX_PASSES = sys.argv[1] if len(sys.argv) > 1 else "50"
TIMEOUT_SECONDS = int(sys.argv[2]) if len(sys.argv) > 2 else 900


def clear_tracks(board: pcbnew.BOARD) -> None:
    for track in list(board.GetTracks()):
        board.Remove(track)


def configure_board_rules(board: pcbnew.BOARD) -> None:
    settings = board.GetDesignSettings()
    settings.m_TrackMinWidth = MM(0.20)
    settings.m_MinClearance = MM(0.20)
    settings.m_ViasMinSize = MM(0.60)
    settings.m_ViasMinDrill = MM(0.30)


def pad_center(board: pcbnew.BOARD, ref: str, pin: str):
    footprint = board.FindFootprintByReference(ref)
    if footprint is None:
        raise RuntimeError(f"missing footprint {ref}")
    for pad in footprint.Pads():
        if pad.GetName() == pin or pad.GetNumber() == pin:
            return pad.GetCenter(), pad.GetNet()
    raise RuntimeError(f"missing pad {ref}.{pin}")


def add_enb_completion(board: pcbnew.BOARD) -> None:
    """Complete the one ENB connection FreeRouting leaves open on this layout."""
    start, net = pad_center(board, "U1", "11")
    end, end_net = pad_center(board, "R8", "1")
    if net.GetNetname() != "ENB" or end_net.GetNetname() != "ENB":
        raise RuntimeError(f"unexpected ENB nets: {net.GetNetname()} {end_net.GetNetname()}")

    mid = V2(start.x, end.y)
    for a, b in ((start, mid), (mid, end)):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(a)
        track.SetEnd(b)
        track.SetLayer(pcbnew.B_Cu)
        track.SetWidth(MM(0.25))
        track.SetNet(net)
        board.Add(track)

    via = pcbnew.PCB_VIA(board)
    via.SetPosition(end)
    via.SetDrill(MM(0.30))
    via.SetWidth(MM(0.60))
    via.SetNet(net)
    board.Add(via)


def main() -> None:
    if not JAR.exists():
        raise FileNotFoundError(f"FreeRouting JAR not found: {JAR}")

    if not UNROUTED.exists():
        shutil.copy2(PCB, UNROUTED)

    shutil.copy2(UNROUTED, ROUTED)
    board = pcbnew.LoadBoard(str(ROUTED))
    clear_tracks(board)
    configure_board_rules(board)
    pcbnew.SaveBoard(str(ROUTED), board)

    board = pcbnew.LoadBoard(str(ROUTED))
    exported = pcbnew.ExportSpecctraDSN(board, str(DSN))
    print(f"DSN export: {exported} -> {DSN}")
    if not exported:
        raise RuntimeError("DSN export failed")

    cmd = [
        "java",
        "-jar",
        str(JAR),
        "-de",
        str(DSN),
        "-do",
        str(SES),
        "-mp",
        MAX_PASSES,
        "-mt",
        "8",
        "-da",
        "--gui.enabled=false",
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
    print(f"FreeRouting rc: {result.returncode}")
    print("FreeRouting stdout tail:")
    print("\n".join(result.stdout.splitlines()[-20:]))
    if result.stderr.strip():
        print("FreeRouting stderr tail:")
        print("\n".join(result.stderr.splitlines()[-12:]))

    if result.returncode != 0:
        raise RuntimeError("FreeRouting exited with a nonzero status")
    if not SES.exists() or SES.stat().st_size == 0:
        raise RuntimeError("FreeRouting did not produce an SES file")

    board = pcbnew.LoadBoard(str(ROUTED))
    clear_tracks(board)
    imported = pcbnew.ImportSpecctraSES(board, str(SES))
    print(f"SES import: {imported} <- {SES}")
    if not imported:
        raise RuntimeError("SES import failed")

    configure_board_rules(board)
    add_enb_completion(board)
    pcbnew.SaveBoard(str(ROUTED), board)
    shutil.copy2(ROUTED, PCB)

    routed_board = pcbnew.LoadBoard(str(PCB))
    tracks = len(list(routed_board.GetTracks()))
    vias = sum(1 for item in routed_board.GetTracks() if isinstance(item, pcbnew.PCB_VIA))
    print(f"Saved routed board: {PCB}")
    print(f"Backup unrouted board: {UNROUTED}")
    print(f"Tracks/items: {tracks}; vias: {vias}")


if __name__ == "__main__":
    main()
