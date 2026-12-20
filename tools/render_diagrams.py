#!/usr/bin/env python3
"""Render editable diagram sources into their checked-in SVG views."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render editable diagram sources into their checked-in SVG views."
    )
    parser.parse_args()
    if shutil.which("dot") is None:
        print("render_diagrams: Graphviz 'dot' is not installed", file=sys.stderr)
        return 1
    folder = Path(__file__).resolve().parents[1] / "docs/diagrams"
    for dot in sorted(folder.glob("*.dot")):
        subprocess.run(["dot", "-Tsvg", str(dot), "-o", str(dot.with_suffix(".svg"))], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
