"""Route the LED blinker via the freerouting-autoroute skill backend (FreeroutingCommands).

Routing ONLY — no ground pour, no stitching vias (those are separate, opt-in steps).
Routes the clean placement board; result saved to led_blinker.kicad_pcb.
"""
import importlib.util
import pcbnew

BACKEND = "/home/boltzmann6/chip_design/chip_design/pcb_boltz/vendor/KiCAD-MCP-Server/python/commands/freerouting.py"
BOARD   = "/home/boltzmann6/chip_design/chip_design/rutwik/led_blinker.kicad_pcb"
JAR     = "/home/boltzmann6/chip_design/chip_design/layout_generation/freerouting/integrations/KiCad/kicad-freerouting/plugins/jar/freerouting-2.1.0.jar"

# Dynamic import (avoids __init__.py dependency issues, per skill guidance)
spec = importlib.util.spec_from_file_location("freerouting", BACKEND)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
FreeroutingCommands = mod.FreeroutingCommands

board = pcbnew.LoadBoard(BOARD)
fr = FreeroutingCommands(board)

# Step 1: prerequisites
check = fr.check_freerouting({"freeroutingJar": JAR})
print("CHECK:", {k: check[k] for k in ("ready", "execution_mode") if k in check} or check)
if not check.get("ready"):
    print("NOT READY:", check)
    raise SystemExit(1)

# Step 2: autoroute (DSN -> JAR -> SES -> save)
result = fr.autoroute({
    "boardPath": BOARD,
    "freeroutingJar": JAR,
    "maxPasses": 20,
    "timeout": 120,
})
print("=== AUTOROUTE RESULT ===")
print("success:", result.get("success"))
print("message:", result.get("message"))
if result.get("success"):
    print("mode:", result.get("mode"), "| elapsed_s:", result.get("elapsed_seconds"))
    print("board_stats:", result.get("board_stats"))
else:
    print("error:", result.get("errorDetails") or result.get("error"))
