"""This plugin's edge type slugs, read from its own edge definitions.

TAP names a plugin edge `<ACTION>_<OBJECT>__<plugin slug>` (req-tap-plugin-edge-naming), and the
name is declared once, as the `slug` of `edges/<ACTION>_<OBJECT>.edge.json` (registered by the
manifest's `[edges]` table). Code that needs a slug reads it here, so no second spelling exists.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

_EDGES_DIR = Path(__file__).resolve().parent / "edges"


@cache
def edge_type(name: str) -> str:
    """The declared slug of `edges/<name>.edge.json`, e.g. CONTAINS_INDICATOR -> CONTAINS_INDICATOR__fedramp_20x_ksi."""
    slug = json.loads((_EDGES_DIR / f"{name}.edge.json").read_text(encoding="utf-8"))["slug"]
    if not isinstance(slug, str) or not slug.startswith(f"{name}__"):
        raise ValueError(f"edges/{name}.edge.json declares slug {slug!r}, not {name}__<plugin slug>")
    return slug


CONTAINS_INDICATOR = edge_type("CONTAINS_INDICATOR")
