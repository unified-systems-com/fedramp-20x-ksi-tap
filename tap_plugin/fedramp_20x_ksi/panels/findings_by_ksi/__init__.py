"""Findings By KSI — plugin-owned table panel grouped by indicator.

Renders all open findings on assets as a Tabulator table grouped by KSI code. Sister
panel to findings_by_system (same dataset, different group_by). A finding with no
CONCERNS_COMPLIANCE_CONTROL link is listed under the "(no KSI)" group, never dropped
(Q62, 2026-12-03). See spec-fedramp-20x-ksi-findings-page.md.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, ClassVar

from tap_plugin.fedramp_20x_ksi.panels.findings_table_helpers import load_findings_rows
from tap_web.utils import safe_json

if TYPE_CHECKING:
    from django.http import HttpRequest

    from tap_web.models import Panel

logger = logging.getLogger(__name__)


class FindingsByKsiPanelType:
    slug: ClassVar[str] = "findings_by_ksi"
    label: ClassVar[str] = "Findings By KSI"
    view: ClassVar[str] = "fedramp_20x_ksi/panels/findings_by_ksi.html"
    css: ClassVar[list[str]] = [
        "tap_web/css/lib/tabulator.min.css",
        "fedramp_20x_ksi/css/findings_table.css",
    ]
    js: ClassVar[list[str]] = [
        "tap_web/js/lib/tabulator.min.js",
        "fedramp_20x_ksi/js/findings_by_ksi.js",
    ]
    config_defaults: ClassVar[dict[str, Any]] = {}

    @classmethod
    def get_view_context(cls, panel: Panel, request: HttpRequest) -> dict[str, Any]:
        try:
            rows = load_findings_rows(panel)
        except LookupError as exc:
            return {"findings_rows_json": safe_json([]), "findings_error": str(exc)}
        except Exception as exc:  # noqa: BLE001
            logger.exception(
                "[6fad] findings_by_ksi search execution failed for panel %s",
                panel.entity_id,
            )
            return {
                "findings_rows_json": safe_json([]),
                "findings_error": f"Search execution failed: {exc}",
            }

        return {
            "findings_rows_json": safe_json(rows),
            "findings_error": None,
            "findings_count": len(rows),
        }
