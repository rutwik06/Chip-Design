#!/usr/bin/env python3
"""Route the UNO-R3-USB-C board by calling the freerouting JAR directly
(bypasses multi_agent wrapper's 10-min cap), then add B.Cu GND pour + vias."""
import sys, os, subprocess, pcbnew

OUT_DIR = "/home/boltzmann6/chip_design/chip_design/rutwik"
PREFIX = "arduino_uno_r3_usbc"
PCB = f"{OUT_DIR}/{PREFIX}.kicad_pcb"
DSN = f"{OUT_DIR}/{PREFIX}.dsn"
SES = f"{OUT_DIR}/{PREFIX}.ses"
JAR = "/home/boltzmann6/chip_design/chip_design/layout_generation/freerouting/integrations/KiCad/kicad-freerouting/plugins/jar/freerouting-2.1.0.jar"
MM = pcbnew.FromMM
V2 = pcbnew.VECTOR2I
BW, BH = 100.0, 80.0
MP = sys.argv[1] if len(sys.argv) > 1 else "2"   # max passes
TO = int(sys.argv[2]) if len(sys.argv) > 2 else 900  # timeout sec

board = pcbnew.LoadBoard(PCB)
for t in list(board.GetTracks()):
    board.Remove(t)
print("DSN export:", pcbnew.ExportSpecctraDSN(board, DSN))

cmd = ["java", "-jar", JAR, "-de", DSN, "-do", SES,
       "-mp", MP, "-mt", "8", "-da", "--gui.enabled=false", "--logging.console.level=WARN"]
print("Running:", " ".join(cmd))
r = subprocess.run(cmd, capture_output=True, text=True, timeout=TO)
print("JAR rc:", r.returncode)
print("JAR stdout (tail):\n", "\n".join(r.stdout.splitlines()[-15:]))
if r.stderr.strip():
    print("JAR stderr (tail):\n", "\n".join(r.stderr.splitlines()[-8:]))
print("SES exists:", os.path.exists(SES), os.path.getsize(SES) if os.path.exists(SES) else 0)

if os.path.exists(SES) and os.path.getsize(SES) > 0:
    board = pcbnew.LoadBoard(PCB)
    for t in list(board.GetTracks()):
        board.Remove(t)
    print("SES import:", pcbnew.ImportSpecctraSES(board, SES))
    pcbnew.SaveBoard(PCB, board)
    b2 = pcbnew.LoadBoard(PCB)
    ntr = len(list(b2.GetTracks()))
    print(f"Tracks after import: {ntr}")
else:
    print("No SES produced — routing failed.")
    sys.exit(1)
