"""Assign the TP4056 (U1) footprint in tp4056_battery_charger.kicad_sch so the
schematic is the single source of truth for sch -> netlist -> pcb derivation.

Only U1 is missing a footprint (J1/J2 and all passives already assigned by
schematic_gen). Uses the proven fix_sch_footprints.py per-symbol pattern, with a backup.
Reversible: restore from tp4056_battery_charger_sch_backup.kicad_sch.
"""
import re
from pathlib import Path

SCH = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger.kicad_sch"
BACKUP = "/home/boltzmann6/chip_design/chip_design/rutwik/tp4056_battery_charger_sch_backup.kicad_sch"

FP = {
    "U1": "Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm",  # 8-pin + pad 9 EPAD
}

t = Path(SCH).read_text()
Path(BACKUP).write_text(t)  # backup

# Isolate each placed instance-symbol block (header/lib_symbols stay in parts[0])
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
    out.append(delim)
    out.append(block)

Path(SCH).write_text("".join(out))
print(f"set {len(done)} footprint(s):")
for r in sorted(done):
    print(f"  {r}: {done[r]}")
miss = [r for r in FP if r not in done]
print("MISSING:", miss if miss else "none")
