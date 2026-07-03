"""Set the 14 Footprint properties in mkr_can_shield.kicad_sch to the parts the PCB uses,
so the schematic is the source of truth (enables sch -> netlist -> pcb derivation).

Per-symbol edit (matched by Reference). Reversible: backup at mkr_can_shield_sch_backup.kicad_sch.
"""
import re

SCH = "/home/boltzmann6/chip_design/chip_design/rutwik/mkr_can_shield.kicad_sch"
FP = {
    "J1": "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
    "J2": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "U1": "Package_SO:SOIC-18W_7.5x11.6mm_P1.27mm",
    "U2": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "Y1": "Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm",
    "C3": "Capacitor_SMD:C_0603_1608Metric", "C4": "Capacitor_SMD:C_0603_1608Metric", "C5": "Capacitor_SMD:C_0603_1608Metric",
    "R1": "Resistor_SMD:R_0603_1608Metric",  "R2": "Resistor_SMD:R_0603_1608Metric",
    "R3": "Resistor_SMD:R_0603_1608Metric",  "R4": "Resistor_SMD:R_0603_1608Metric",
    "D1": "Diode_SMD:D_0402_1005Metric",     "D2": "Diode_SMD:D_0402_1005Metric",
}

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
print(f"set {len(done)} footprints:")
for r in sorted(done): print(f"  {r}: {done[r]}")
miss = [r for r in FP if r not in done]
print("MISSING:", miss if miss else "none")
