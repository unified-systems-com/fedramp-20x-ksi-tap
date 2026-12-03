"""Shared row-building helpers for the Findings page panels.

The findings_by_system and findings_by_ksi panels render the same dataset
(all open findings with their CARRIES_COMPLIANCE_FINDING parent and any CONCERNS_COMPLIANCE_CONTROL
linkage) under different group-by lenses. This module centralizes the
envelope→row flattening so both panels stay in sync. See
spec-fedramp-20x-ksi-findings-page.md.
"""

from __future__ import annotations

import logging
import math
from datetime import UTC, datetime
from typing import Any

from tap_plugin.fedramp_20x_ksi.panels.search_shapes import edge_body, node_body, node_entity

logger = logging.getLogger(__name__)


def panel_searches(panel: Any) -> list[Any]:
    """Every Search the panel USES_SEARCH, oldest edge first (the Findings page links two)."""
    from tap_grid.models import Edge, Search

    edges = (
        Edge.objects.filter(from_entity=panel.entity, edge_type="USES_SEARCH")
        .select_related("to_entity")
        .order_by("entity__created_at")
    )
    targets = [e.to_entity_id for e in edges]
    by_entity = {s.entity_id: s for s in Search.objects.select_related("entity").filter(entity_id__in=targets)}
    missing = [t for t in targets if t not in by_entity]
    if missing:
        logger.warning("[3c71] USES_SEARCH edges from panel %s point to missing Search entities %s", panel.entity_id, missing)
    return [by_entity[t] for t in targets if t in by_entity]


def union_envelopes(envelopes: list[dict[str, Any]]) -> dict[str, Any]:
    """One envelope holding every node and edge of `envelopes`, each once (keyed by entity id)."""
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}
    for env in envelopes:
        for n in env.get("nodes", []):
            eid = node_entity(n).get("entity_id")
            if eid:
                nodes.setdefault(str(eid), n)
        for e in env.get("edges", []):
            eid = node_entity(e).get("entity_id")
            if eid:
                edges.setdefault(str(eid), e)
    return {"nodes": list(nodes.values()), "edges": list(edges.values())}


def load_findings_rows(panel: Any) -> list[dict[str, Any]]:
    """Run every search the panel uses and build the joined rows (see build_findings_rows).

    Raises whatever execute_search raises; the panels turn that into their error state.
    """
    from tap_grid.search import execute_search

    searches = panel_searches(panel)
    if not searches:
        raise LookupError("No search linked to this panel.")
    envelopes = []
    for search in searches:
        result = execute_search(search, layer="extended")
        envelopes.append(result["results"] if "results" in result else result)
    return build_findings_rows(union_envelopes(envelopes))


def build_findings_rows(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    """Walk the gryphon subgraph envelope and emit a flat row payload.

    Nodes and edges are read with the shared shape reader (panels/search_shapes.py), which
    accepts the enveloped shape ({"entity", "node"} / {"edge"}) and the flat shape current
    core returns (spine fields at the top level, body under "data"), and fails closed on
    anything else.

    Rows are the findings that sit on an asset (a CARRIES_COMPLIANCE_FINDING edge to them).
    Each is joined to its KSI by finding id from the CONCERNS_COMPLIANCE_CONTROL edges in the
    same envelope. The Findings page builds that envelope from two searches (findings on
    assets; finding->KSI links), because Gryphon has no optional join yet (see the WORKAROUND
    beside the join below). A finding with no KSI link keeps empty ksi_* fields and is never
    dropped; a KSI with no findings yields no row.

    Each row carries everything either panel needs:
      finding_id, title, system_name, system_id, summary, description,
      ksi_id, ksi_code, ksi_name, ksi_relationship, created_at, age_days.
    """
    nodes_by_id: dict[str, dict[str, Any]] = {}
    for n in envelope.get("nodes", []):
        ent = node_entity(n)
        eid = ent.get("entity_id")
        if eid:
            nodes_by_id[str(eid)] = n

    parents_by_finding: dict[str, str] = {}
    ksi_links_by_finding: dict[str, dict[str, Any]] = {}
    for edge in envelope.get("edges", []):
        eb = edge_body(edge)
        et = eb.get("edge_type")
        if et == "CARRIES_COMPLIANCE_FINDING__compliance_core":
            finding_id = eb.get("to_entity_id")
            parent_id = eb.get("from_entity_id")
            if finding_id and parent_id and finding_id not in parents_by_finding:
                parents_by_finding[finding_id] = parent_id
        elif et == "CONCERNS_COMPLIANCE_CONTROL__compliance_core":
            finding_id = eb.get("from_entity_id")
            ksi_id = eb.get("to_entity_id")
            if finding_id and ksi_id and finding_id not in ksi_links_by_finding:
                rel = (eb.get("properties") or {}).get("relationship_type", "")
                ksi_links_by_finding[finding_id] = {
                    "ksi_id": ksi_id,
                    "relationship": rel,
                }

    rows: list[dict[str, Any]] = []
    for n in envelope.get("nodes", []):
        ent = node_entity(n)
        if ent.get("entity_type") != "compliance_core__compliance_finding":
            continue

        finding_id = ent.get("entity_id")
        if not finding_id:
            continue
        finding_id = str(finding_id)
        if finding_id not in parents_by_finding:
            # Not on an asset: it came in through the KSI-links search only, so it is not a row.
            continue

        parent_id = parents_by_finding.get(finding_id)
        parent = nodes_by_id.get(parent_id or "") if parent_id else None

        finding_body = node_body(n)
        parent_ent = node_entity(parent or {})
        parent_body = node_body(parent or {})

        # The join of the two Findings-page searches, by finding id, in plugin code.
        # WORKAROUND(unified-systems-com/tap#1564): replace with one search using an optional
        # KSI join once Gryphon's OPTIONAL MATCH can return the optional side (today it only
        # counts it, behind a node-only mandatory scan).
        ksi_link = ksi_links_by_finding.get(finding_id) or {}
        ksi_id = ksi_link.get("ksi_id") or ""
        ksi_code = ""
        ksi_name = ""
        if ksi_id:
            ksi_node = nodes_by_id.get(ksi_id) or {}
            ksi_body = node_body(ksi_node)
            ksi_ent = node_entity(ksi_node)
            ksi_code = ksi_body.get("code") or ""
            ksi_name = ksi_ent.get("name") or ksi_body.get("name") or ""

        created_at = ent.get("created_at")
        rows.append(
            {
                "finding_id": finding_id,
                "title": ent.get("name") or finding_body.get("name") or "",
                "system_name": parent_ent.get("name") or parent_body.get("name") or "",
                "system_id": parent_id or "",
                "summary": finding_body.get("summary") or "",
                "description": finding_body.get("description") or "",
                "ksi_id": ksi_id,
                "ksi_code": ksi_code,
                "ksi_name": ksi_name,
                "ksi_relationship": ksi_link.get("relationship", ""),
                "created_at": created_at,
                "age_days": _age_in_days(created_at),
            }
        )

    rows.sort(
        key=lambda r: (
            r["age_days"] if r["age_days"] is not None else 10**9,
            -(_iso_to_epoch(r["created_at"]) or 0),
        )
    )
    return rows


def _age_in_days(created_at_iso: str | None) -> int | None:
    if not created_at_iso:
        return None
    try:
        dt = datetime.fromisoformat(created_at_iso)
    except ValueError, TypeError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    delta = datetime.now(UTC) - dt
    age_days_float = delta.total_seconds() / 86400.0
    if age_days_float < 0:
        return 0
    return math.floor(age_days_float + 0.5)


def _iso_to_epoch(created_at_iso: str | None) -> float | None:
    if not created_at_iso:
        return None
    try:
        dt = datetime.fromisoformat(created_at_iso)
    except ValueError, TypeError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.timestamp()
