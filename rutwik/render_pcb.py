"""Render the routed PCB to a single multi-layer SVG via pcbnew PLOT_CONTROLLER
(no global fp-lib-table dependency -> works around the corrupted table)."""
import glob
import pcbnew

PCB = "/home/boltzmann6/chip_design/chip_design/rutwik/flyback_converter.kicad_pcb"
OUT = "/home/boltzmann6/chip_design/chip_design/rutwik/pcb_render"
import os
os.makedirs(OUT, exist_ok=True)

b = pcbnew.LoadBoard(PCB)
pc = pcbnew.PLOT_CONTROLLER(b)
po = pc.GetPlotOptions()
po.SetOutputDirectory(OUT)
po.SetScale(1.0)
po.SetUseAuxOrigin(False)
po.SetMirror(False)

lset = pcbnew.LSET()
lset.AddLayer(pcbnew.F_Cu)
lset.AddLayer(pcbnew.B_Cu)
silk = pcbnew.F_SilkS if hasattr(pcbnew, "F_SilkS") else pcbnew.F_Silkscreen
lset.AddLayer(silk)
lset.AddLayer(pcbnew.Edge_Cuts)

pc.OpenPlotfile("flyback_pcb", pcbnew.PLOT_FORMAT_SVG, "F.Cu+B.Cu+Silk+Edge")
try:
    pc.PlotLayers(lset.Seq())
    print("used PlotLayers")
except Exception as e:
    print("PlotLayers failed, one-by-one:", e)
    for layer, nm in [(pcbnew.F_Cu, "F_Cu"), (pcbnew.B_Cu, "B_Cu"), (silk, "Silk"), (pcbnew.Edge_Cuts, "Edge")]:
        pc.SetLayer(layer)
        pc.PlotLayer()
pc.ClosePlot()
print("svg files:", glob.glob(OUT + "/flyback_pcb*.svg"))
