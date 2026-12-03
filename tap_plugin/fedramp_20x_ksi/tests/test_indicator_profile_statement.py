"""The indicator profile's first-paint statement (req-ksi-profile-statement).

A class level's own statement wins for the initially active (first) class; the indicator's
statement (`description`) is the fallback when that level has none, as with a CR26 v33
force-only level. Mirrors the badge toggle in panel-ksi-indicator-profile.js.
"""

from __future__ import annotations

from tap_plugin.fedramp_20x_ksi.panels.indicator_profile import initial_display_statement


def test_first_class_statement_wins_over_the_indicator_statement():
    node = {
        "description": "generic",
        "classes": ["b", "c"],
        "class_variants": {"b": {"statement": "specific", "force": "MUST"}, "c": {"statement": None, "force": "MUST"}},
    }
    assert initial_display_statement(node) == "specific"


def test_force_only_level_falls_back_to_the_indicator_statement():
    node = {
        "description": "generic",
        "classes": ["a", "b"],
        "class_variants": {"a": {"statement": None, "force": "MAY"}, "b": {"statement": None, "force": "MUST"}},
    }
    assert initial_display_statement(node) == "generic"


def test_empty_level_statement_is_shown_as_sent_not_replaced():
    node = {"description": "generic", "classes": ["a"], "class_variants": {"a": {"statement": "", "force": "MAY"}}}
    assert initial_display_statement(node) == ""


def test_no_levels_shows_the_indicator_statement():
    assert initial_display_statement({"description": "generic", "classes": ["b"], "class_variants": None}) == "generic"


def test_nothing_observed_shows_empty():
    node = {"description": None, "classes": ["a"], "class_variants": {"a": {"statement": None, "force": "MAY"}}}
    assert initial_display_statement(node) == ""
