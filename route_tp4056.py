"""Autoroute tp4056_battery_charger.kicad_pcb with FreeRouting (traces only, no pour).

Pipeline (via the KiCAD-MCP-Server FreeroutingCommands backend):
  backup unrouted -> check_freerouting -> DSN export -> java freerouting -> SES import -> save.
Backs up the placed board to tp4056_battery_charger_unrouted.kicad_pcb first.
"""
import importlib.util
import shutil
import pcbnew
from pathlib import Path

MAIN = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger.kicad_pcb"
UNROUTED = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger_unrouted.kicad_pcb"
FR_MOD = "/home/boltzmann6/chip_design/chip_design/pcb_boltz/vendor/KiCAD-MCP-Server/python/commands/freerouting.py"

# 1. backup unrouted (preserve placed board)
if not Path(UNROUTED).exists():
    shutil.copy2(MAIN, UNROUTED)
    print(f"backed up unrouted -> {UNROUTED}")

spec = importlib.util.spec_from_file_location("freerouting", FR_MOD)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
FreeroutingCommands = mod.FreeroutingCommands

board = pcbnew.LoadBoard(MAIN)
fr = FreeroutingCommands(board)

# 2. check prerequisites
check = fr.check_freerouting({})
print("CHECK:", {k: check[k] for k in ("ready", "execution_mode", "java_version") if k in check})
if not check.get("ready"):
    print("NOT READY:", check)
    raise SystemExit(1)

# 3. autoroute (small board -> fast)
result = fr.autoroute({
    "boardPath": MAIN,
    "maxPasses": 25,
    "timeout": 180,
})
print("=== AUTOROUTE RESULT ===")
for k in ("success", "message", "mode", "elapsed_seconds"):
    if k in result:
        print(f"{k}: {result[k]}")
if result.get("success"):
    st = result.get("board_stats", {})
    print("board_stats:", st)
else:
    print("errorDetails:", result.get("errorDetails", ""))
