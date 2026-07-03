# PCB / Electronics Scope Discipline (CRITICAL)

Do ONLY what is explicitly requested. Restraint is the default — never expand scope to
"deliver something more complete." Fidelity to the request beats perceived completeness.

## Scope is literal — a request maps to exactly these outputs
| Request says                              | Do this, and ONLY `this                                                                  |
|-------------------------------------------|-----------------------------------------------------------------------------------------|
| "schematic" / "circuit"                   | `.kicad_sch` (components + nets). No layout, no routing.                                |
| "layout" / "place components" / "board"   | `.kicad_pcb` = placement + board outline (Edge.Cuts) + netlist. NO routing, pour, vias, or mounting holes. |
| "route" / "autoroute" / "freerouting"     | Add traces only (via the `freerouting-autoroute` skill). No pour.                       |
| "pour" / "ground plane" / "stitching vias"| Add the pour/vias only.                                                                 |
| "gerbers" / "fabrication files"           | Export only.                                                                            |

## Hard rules
1. **A skill's default is the scope boundary.** If a skill defaults an option OFF
   (e.g. `autoroute=False`), never silently turn it ON without an explicit ask.
2. **Never add routing, copper pours, vias, mounting holes, or extra components**
   unless the user names them. Capability is not authorization ("I can" ≠ "I should").
3. **Ambiguous scope → ask, don't assume the bigger version.** If a request could mean
   "just X" or "X + Y + Z", stop at X and confirm before continuing.
4. **Stop at the smaller deliverable and offer the next step**, rather than building the
   "complete" version unprompted.

Applies beyond PCB: match the literal scope of any request and confirm before expanding.
