#!/usr/bin/env python3
"""Export a KiCad schematic to a KiCad XML netlist for layout generation.

This script is the reusable schematic-to-netlist handoff point. It does not
create PCB layouts; it produces the .net.xml file that the layout_generation
workflow should consume as netlist_xml_path.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TypedDict


class NetlistSummary(TypedDict):
    components: int
    footprint_components: int
    nets: int
    skipped_no_footprint: list[str]


def default_netlist_path(schematic: Path) -> Path:
    return schematic.with_suffix(".net.xml")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export a KiCad .kicad_sch file to a KiCad XML .net.xml netlist."
    )
    parser.add_argument(
        "schematic",
        type=Path,
        help="Input KiCad schematic path (.kicad_sch).",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Output KiCad XML netlist path. Defaults to <schematic-stem>.net.xml.",
    )
    return parser.parse_args()


def validate_schematic_path(schematic: Path) -> Path:
    schematic = schematic.expanduser().resolve()
    if not schematic.exists():
        raise FileNotFoundError(f"schematic not found: {schematic}")
    if not schematic.is_file():
        raise ValueError(f"schematic path is not a file: {schematic}")
    if schematic.suffix != ".kicad_sch":
        raise ValueError(f"expected a .kicad_sch file, got: {schematic}")
    return schematic


def export_kicad_xml_netlist(schematic: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "kicad-cli",
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "--output",
        str(output),
        str(schematic),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "unknown kicad-cli error"
        raise RuntimeError(f"netlist export failed: {message}")


def netlist_from_schematic(schematic_path: Path, output_path: Path | None = None) -> Path:
    """Generate a KiCad XML netlist from a schematic and return its path."""
    schematic = validate_schematic_path(schematic_path)
    output = output_path.expanduser().resolve() if output_path else default_netlist_path(schematic)
    export_kicad_xml_netlist(schematic, output)
    return output


def summarize_netlist(netlist: Path) -> NetlistSummary:
    root = ET.parse(netlist).getroot()
    components = root.findall(".//components/comp")
    nets = root.findall(".//nets/net")

    skipped_no_footprint = []
    footprint_components = 0
    for comp in components:
        ref = comp.get("ref", "")
        footprint = comp.findtext("footprint", "").strip()
        if footprint:
            footprint_components += 1
        else:
            skipped_no_footprint.append(ref)

    return {
        "components": len(components),
        "footprint_components": footprint_components,
        "nets": len(nets),
        "skipped_no_footprint": skipped_no_footprint,
    }


def print_summary(schematic: Path, netlist: Path, summary: NetlistSummary) -> None:
    skipped = summary["skipped_no_footprint"]
    skipped_text = ", ".join(skipped) if skipped else "none"
    print(f"Schematic: {schematic}")
    print(f"Netlist XML: {netlist}")
    print(f"Components: {summary['components']}")
    print(f"Components with footprints: {summary['footprint_components']}")
    print(f"Nets: {summary['nets']}")
    print(f"Skipped by layout later because no footprint: {skipped_text}")
    print()
    print("layout_generation handoff:")
    print(f"  netlist_xml_path='{netlist}'")


def main() -> int:
    args = parse_args()
    try:
        schematic = validate_schematic_path(args.schematic)
        output = netlist_from_schematic(schematic, args.output)
        summary = summarize_netlist(output)
        print_summary(schematic, output, summary)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
