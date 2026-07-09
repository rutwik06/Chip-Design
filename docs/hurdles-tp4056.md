# Build Hurdles — TP4056 Li-Ion Battery Charger

A retrospective of the hurdles hit while generating the **schematic → layout → routing** for
`tp4056_battery_charger`. Each item is tagged:

- **skill defect** — a real bug/limitation in a skill that required working around or produced wrong output.
- **skill characteristic** — a design choice of the skill that's non-obvious but not broken.
- **authoring** — an omission in how the circuit was specified (my side), not the skill.
- **cosmetic** — harmless; doesn't affect electrical correctness.
- **non-skill** — unrelated to any skill.

---

## 1. Schematic — `schematic_gen`

Most hurdles were here, and most were skill-related.

### 1.1 TP4056 is not a built-in seed type → dynamic symbol load — *skill characteristic*
`schematic_gen` ships ~13 seed symbols (R, C, LED, diode, transistor, opamp, connector, regulator,
switch). The TP4056 isn't one, so it had to be loaded dynamically from the installed KiCad library
as `Battery_Management:TP4056-42-ESOP8` via the `"Library:SymbolName"` type. The skill supports
this, but it's the less-documented path for ICs, and required manually extracting the pinout from
`/usr/share/kicad/symbols/Battery_Management.kicad_sym` to know pin numbers/names.
**Resolution:** referenced the IC by `"type": "Battery_Management:TP4056-42-ESOP8"`; dynamic loader
injected it (`engine/backends/dynamic_symbol_loader.py`).

### 1.2 Pin names carry markup (`~{CHRG}`, `V_{CC}`) — *skill characteristic*
The TP4056 symbol uses KiCad overline/subscript markup in pin names. To avoid matching those
escaped strings, I referenced every TP4056 pin by **number** (1–9). This works because the engine
matches a pin reference against **both** its number and its name
(`engine/schematic_engine.py:457`).
**Resolution:** used numeric pin IDs (`U1."4"`, `U1."7"`, …) in the circuit JSON.

### 1.3 Label-collision defect → "pins not connected" (the one the user caught) — **skill defect**
This is the only hurdle that actually broke the output. `schematic_gen` achieves net connectivity
by placing a **global label + a 7.62 mm stub wire at every pin**, oriented *away from the
component body* (`_route_net` at `engine/schematic_engine.py:537`, `_add_oriented_label` at
`:687`). These label stubs are **always drawn** (no crossing check — only wires are gated by
`_would_cross`); the stubs are pre-registered at `:244`.

In the first layout, R1 and R2 were stacked on the same vertical line, only 12.7 mm apart. R1.pin2
(bottom pin) emitted its stub **downward**, and R2.pin1 (top pin) emitted its stub **upward**, so
the two stubs overlapped in the 5 mm gap and each label landed on the *wrong* resistor. Visually
both pins looked disconnected.

Crucially, **ERC reported 0 errors / 0 warnings** the whole time, because dangling *passive* pins
(R/LED pins are type `passive`) are not flagged by ERC — the defect was invisible to the electrical
checker and only caught by eye.

**Resolution (worked around at the circuit level):** relayouted so the two LED chains sit in
**separate columns** with ≥~20 mm spacing, and shortened net names (`LED1`, `LED2`, `CHRG`,
`STDBY`) so labels stay compact. Verified with a stub-overlap analysis (0 colliding different-net
stubs) and a rendered PNG. *This is a genuine defect in `schematic_gen`'s wiring strategy — it
should either skip the stub when a wire already connects a pin, or detect and avoid pin-pin stub
overlap.*

### 1.4 ERC log undercounts warnings; `lib_symbol_mismatch` — *cosmetic skill issue*
The generation log prints `ERC passed: 0 errors, 0 warnings`, but the actual `kicad-cli sch erc`
report contains **8 `[lib_symbol_mismatch]` warnings**: the lib-symbols injected by the engine's
text manipulation don't byte-match the installed KiCad library versions. Electrically harmless (0
errors; symbols render and connect correctly) and clearable in KiCad via *Inspect → Update Symbols
from Library*. The misleading "0 warnings" line is an undercount in the skill's own ERC parsing.
**Resolution:** none needed; reported the real numbers.

---

## 2. Layout — `layout_generation`

One upstream gap, then it was clean.

### 2.1 TP4056 had no footprint — *authoring omission + schematic_gen gap*
The netlist export requires every component to carry a KiCad footprint ID. All passives/LEDs and
the connectors had footprints (passives/LED from the circuit JSON; the seed `connector_01x02` type
auto-resolves to `PinHeader_1x02…`). The TP4056, loaded as a **dynamic symbol**, had none —
`schematic_gen` only emits the footprint you explicitly provide, and none was provided.
**Resolution:** assigned `Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm` via a
`fix_sch_footprints`-style per-symbol regex (with backup), after verifying that footprint's pads
are `1`–`9` (pad 9 = exposed pad, matching the TP4056 symbol's pin-9 EPAD). *The gap is shared: I
should have specified the footprint in the circuit JSON, and `schematic_gen` could make that
requirement clearer for dynamic symbols.*

### 2.2 Placement + DRC — *no issues*
Netlist-driven build (`gen_pcb_from_netlist.py` pattern): 10 footprints placed, nets synced
**pad-by-pad with 0 unresolved pads**, DRC returned **0 violations, 0 footprint errors**. The
`layout_generation` skill itself worked exactly as documented; the only expected DRC noise was
"19 unconnected pads" (= 27 connected pads − 8 nets), which is correct for an unrouted board.

---

## 3. Routing — `freerouting-autoroute`

Essentially no skill-related hurdles — the skill worked as advertised.

- **Prerequisites** — the backend module
  (`…/KiCAD-MCP-Server/python/commands/freerouting.py`), the JAR (`~/.kicad-mcp/freerouting.jar`),
  and Java 21 were all present and version-matched (v2.0.1 ↔ Java 21) exactly as the skill states.
  `check_freerouting` returned `ready: true`, `execution_mode: direct`.
- **Result** — full pipeline (DSN export → `java -jar freerouting.jar` → SES import → save)
  completed in **3.7 s**: **57 track segments + 2 routing vias**, **100% routed** (0 unconnected),
  **0 DRC violations**.

### 3.1 Minor non-skill nits — *non-skill*
- `kicad-cli pcb export svg` writes a single multi-layer file with **no `.svg` extension** (the
  "new behavior" notice); I had to `cp` it to `*.svg` before converting. A CLI quirk, not the skill.
- My own inspection snippet tripped on `pcbnew`'s `IsType` signature (`EDA_ITEM_IsType` wants a
  vector, not a single enum) — fixed by using `t.GetClass() == "PCB_VIA"`. My code, not the skill.

---

## Verdict — were they skill-related?

| Stage | Hurdle | Skill-related? | Broke output? |
|------|--------|:--------------:|:-------------:|
| Schematic | TP4056 dynamic symbol load | characteristic | no |
| Schematic | Pin-name markup | characteristic | no |
| Schematic | **Label-stub collision** | **defect** | **yes (caught by eye; ERC missed it)** |
| Schematic | ERC "0 warnings" undercount / lib_symbol_mismatch | cosmetic | no |
| Layout | TP4056 footprint missing | shared (authoring + schematic_gen) | no (fixed before DRC) |
| Layout | placement/DRC | none | no |
| Routing | prerequisites + pipeline | none | no |
| Routing | svg extension / `IsType` quirk | non-skill | no |

**Bottom line:** Yes — skill-related hurdles were concentrated in `schematic_gen`. The
**label-collision defect is the single output-breaking bug** (and it was invisible to ERC, so the
user caught it by inspecting the rendered schematic). The layout and routing skills were solid; the
only layout hurdle was a schematic-side footprint gap upstream. None of the skill issues required
changing the final board — all were worked around at generation time.
