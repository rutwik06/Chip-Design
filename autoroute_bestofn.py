"""Best-of-N freerouting autoroute for mkr_can_shield.kicad_pcb.

freerouting is stochastic -> run N, score each by DRC (unconnected + 1000*functional_errors),
keep the cleanest. Explicit pcbnew.SaveBoard after each run (backend's internal save does
not persist in KiCad 9.0.7). Traces only; no pour / no added stitching vias.
"""
import pcbnew, importlib.util, shutil, subprocess, re, os
from collections import Counter

BACKEND = "/home/boltzmann6/chip_design/chip_design/pcb_boltz/vendor/KiCAD-MCP-Server/python/commands/freerouting.py"
JAR = "/home/boltzmann6/chip_design/chip_design/layout_generation/freerouting/integrations/KiCad/kicad-freerouting/plugins/jar/freerouting-2.1.0.jar"
SRC = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.kicad_pcb"
TPL = "/home/boltzmann6/chip_design/chip_design/rutwik/_unrouted_template.kicad_pcb"
WORK = "/tmp/mkr_route_work.kicad_pcb"
BEST = "/tmp/mkr_route_best.kicad_pcb"
N = 6

spec = importlib.util.spec_from_file_location("freerouting", BACKEND)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
FreeroutingCommands = mod.FreeroutingCommands

shutil.copy2(SRC, TPL)  # preserve unrouted board as restore template

def drc_counts(path):
    rpt = "/tmp/mkr_route.drc.rpt"
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, path],
                   capture_output=True, text=True, timeout=120)
    txt = open(rpt).read() if os.path.exists(rpt) else ""
    c = Counter(re.findall(r"\[([a-z_]+)\]", txt))
    unconn = c.get("unconnected_items", 0)
    silk = sum(v for k, v in c.items() if k.startswith("silk"))
    bad = sum(c.values()) - unconn - silk   # shorts / clearance / courtyard / mask ...
    return unconn, bad, dict(c)

best = None
for i in range(N):
    shutil.copy2(TPL, WORK)
    board = pcbnew.LoadBoard(WORK)
    fr = FreeroutingCommands(board)
    res = fr.autoroute({"boardPath": WORK, "freeroutingJar": JAR, "maxPasses": 20, "timeout": 120})
    if not res.get("success"):
        print(f"run{i}: FAIL {res.get('message')} :: {res.get('errorDetails','')}")
        continue
    pcbnew.SaveBoard(WORK, board)            # explicit persist
    saved = pcbnew.LoadBoard(WORK)
    n_tr = len(saved.GetTracks())
    unconn, bad, cats = drc_counts(WORK)
    score = unconn + 1000 * bad
    st = res["board_stats"]
    print(f"run{i}: tracks={st['tracks']}(saved {n_tr}) vias={st['vias']} unconn={unconn} bad={bad} score={score} {cats}")
    if best is None or score < best["score"]:
        shutil.copy2(WORK, BEST)
        best = {"run": i, "score": score, "tracks": st["tracks"], "vias": st["vias"],
                "unconn": unconn, "bad": bad, "cats": cats}

shutil.copy2(BEST, SRC)
print(f"\nBEST -> run{best['run']}: score={best['score']} tracks={best['tracks']} vias={best['vias']} unconn={best['unconn']} bad={best['bad']}")
print("cats:", best["cats"])
