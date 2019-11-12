#!/usr/bin/env python3
"""Render editable diagram sources into their checked-in SVG views."""
import subprocess
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "docs/diagrams"
for dot in sorted(folder.glob("*.dot")):
    subprocess.run(["dot", "-Tsvg", str(dot), "-o", str(dot.with_suffix(".svg"))], check=True)
