"""Set Footprint properties in bjt_astable_multivibrator.kicad_sch so the schematic is the
source of truth for PCB derivation (sch -> netlist -> pcb).

Per-symbol edit (matched by Reference). Reversible: backup at
bjt_astable_multivibrator_sch_backup.kicad_sch.

2N3904 is a TO-92 through-hole part (KiCad Transistor_BJT:2N3904 default footprint
TO-92_Inline); passives are 0805 SMD. Pin map for the transistors is handled in the board
builder (2N3904 TO-92: pad1=E, pad2=B, pad3=C).
"""
import re
import shutil

SCH = "/home/boltzmann6/chip_design/chip_design/rutwik/bjt_astable_multivibrator.kicad_sch"
BACKUP = "/home/boltzmann6/chip_design/chip_design/rutwik/bjt_astable_multivibrator_sch_backup.kicad_sch"

FP = {
    "Q1": "Package_TO_SOT_THT:TO-92_Inline",
    "Q2": "Package_TO_SOT_THT:TO-92_Inline",
    "R1": "Resistor_SMD:R_0805_2012Metric",
    "R2": "Resistor_SMD:R_0805_2012Metric",
    "R3": "Resistor_SMD:R_0805_2012Metric",
    "R4": "Resistor_SMD:R_0805_2012Metric",
    "C1": "Capacitor_SMD:C_0805_2012Metric",
    "C2": "Capacitor_SMD:C_0805_2012Metric",
}

shutil.copyfile(SCH, BACKUP)
t = open(SCH).read()
# split so each instance-symbol block is isolated (header/lib_symbols stay in parts[0])
parts = re.split(r'(\(symbol \(lib_id)', t)
out = [parts[0]]
done = {}
for i in range(1, len(parts), 2):
    delim, block = parts[i], (parts[i + 1] if i + 1 < len(parts) else "")
    mref = re.search(r'\(property "Reference" "([A-Z]+\d+)"', block)
    if mref and mref.group(1) in FP:
        ref = mref.group(1)
        newfp = FP[ref]
        block2, c = re.subn(r'(\(property "Footprint" )"[^"]*"',
                            lambda mm, nf=newfp: mm.group(1) + '"' + nf + '"', block, count=1)
        if c:
            done[ref] = newfp
            block = block2
    out.append(delim); out.append(block)

open(SCH, "w").write("".join(out))
print(f"backup -> {BACKUP}")
print(f"set {len(done)} footprints:")
for r in sorted(done):
    print(f"  {r}: {done[r]}")
miss = [r for r in FP if r not in done]
print("MISSING:", miss if miss else "none")
