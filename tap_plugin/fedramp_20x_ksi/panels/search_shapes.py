"""Read gryphon search results in either shape — one reader for every panel in this plugin.

Gryphon results arrive either enveloped (`{"entity": {...}, "node": {...}}`, edges as
`{"edge": {...}}`) or flat (spine fields at the top level with the body under `data`, edge
fields at the top level), which is what current core returns. The compliance view's JS reads
both the same way (`spine()` in panel-ksi-compliance.js). The shape is chosen by which key is
present, never by truthiness, and anything that is neither shape reads as empty (fail closed).
"""

from __future__ import annotations

from typing import Any


def node_entity(n: dict[str, Any]) -> dict[str, Any]:
    """A search result node's spine fields, in either result shape.

    Gryphon results arrive either enveloped (`{"entity": {...}, "node": {...}}`) or flat
    (spine fields at the top level, body under `data`), which is what the current core
    returns. The compliance view's JS already reads both (`spine()` in
    panel-ksi-compliance.js). The shape is chosen by which key is present, never by
    truthiness, and anything that is neither shape reads as empty (fail closed).
    """
    if "entity" in n:
        ent = n["entity"]
        return ent if isinstance(ent, dict) else {}
    return n if "entity_id" in n else {}


def node_body(n: dict[str, Any]) -> dict[str, Any]:
    """A search result node's model fields: `node` when enveloped, `data` when flat."""
    if "entity" in n:
        body = n.get("node")
    elif "entity_id" in n:
        body = n.get("data")
    else:
        body = None
    return body if isinstance(body, dict) else {}


def edge_body(e: dict[str, Any]) -> dict[str, Any]:
    """A search result edge's fields: `edge` when enveloped, the edge itself when flat."""
    if "edge" in e:
        body = e["edge"]
        return body if isinstance(body, dict) else {}
    return e if "edge_type" in e else {}
