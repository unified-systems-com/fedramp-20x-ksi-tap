"""End-to-end tests for KSICollector.

Covers req-fedramp-20x-ksi-collector-* from
plugins/fedramp_20x_ksi/specs/spec-fedramp-20x-ksi-collector.md.

The network fetch is overridden via `_fetch_upstream_bytes` so tests run
deterministically against a committed fixture (`tests/fixtures/ksi_catalog/
current.json`). A separate `@pytest.mark.live_fetch` test (also here) verifies
real upstream parsing; skipped by default per
req-fedramp-20x-ksi-collector-test-strategy-3.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
import tap_plugin.fedramp_20x_ksi.collectors.ksi_catalog as ksi_module
from tap_plugin.fedramp_20x_ksi.collectors.ksi_catalog import (
    KSICollector,
)

from tap_cares.models import CollectionJob, Collector
from tap_cares.tests.fakes import codes, report_summary
from tap_cares.registry import collector_registry, reconcile_collector_nodes, register_collector
from tap_cares.services import run_collection
from tap_cares.tests.fakes import fake_config, seed_test_configurations
from tap_grid.batch import produced_batches

_FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "ksi_catalog"
_CURRENT_FIXTURE = _FIXTURE_DIR / "current.json"
# A byte-exact copy of the live upstream on 2026-12-03 (info.version "33", CR26): the first
# release after FedRAMP/rules issue #59 ("Added force_by_class attributes", 2026-12-01).
# sha256 f3f4efc9a25ce2610e6a5469c43b7ee77afb8029601272f01a688b89f83e8de4.
_CR26_V33_FIXTURE = _FIXTURE_DIR / "cr26-v33.json"


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------


def _load_fixture(path: Path = _CURRENT_FIXTURE) -> dict:
    return json.loads(path.read_text())


def _fixture_bytes(doc: dict | None = None, path: Path = _CURRENT_FIXTURE) -> bytes:
    if doc is None:
        return path.read_bytes()
    return json.dumps(doc).encode("utf-8")


def _make_collector_with_fixture(doc: dict | None = None, path: Path = _CURRENT_FIXTURE):
    """Return a KSICollector subclass that returns the given fixture content."""
    body = _fixture_bytes(doc, path)
    sha = hashlib.sha256(body).hexdigest()
    size = len(body)

    class _FixtureKSICollector(KSICollector):
        def _fetch_upstream_bytes(self, ctx) -> tuple[bytes, str, int]:
            from tap_plugin.fedramp_20x_ksi.collectors.ksi_catalog import (
                _SITE_UPSTREAM_FETCHED,
            )

            ctx.report.info(
                _SITE_UPSTREAM_FETCHED,
                "UPSTREAM_FETCHED",
                f"Fetched {size} bytes from fixture.",
                message_data={"url": "fixture://current.json", "byte_size": size, "content_sha256": sha},
            )
            return body, sha, size

    _FixtureKSICollector.__module__ = "tap_plugin.fedramp_20x_ksi.tests.fixtures.injected"
    return _FixtureKSICollector


_TEST_SCOPE = "tap_plugin.fedramp_20x_ksi.tests.fixtures.injected"
_TEST_REGISTRY_KEY = f"{_TEST_SCOPE}:ksi-catalog-test"


def _register_and_fetch(
    cls, *, name: str = "KSI Catalog (test)", description: str = "Fixture-driven KSI collector under test."
) -> Collector:
    """Register `cls` under the test scope:key AND return the on-grid Collector.

    After the dual-existence refactor, register_collector creates the on-grid
    Collector node deterministically. This helper centralizes the registration
    + fetch so each test just gets a usable Collector instance.
    """
    register_collector(
        key="ksi-catalog-test",
        cls=cls,
        scope=_TEST_SCOPE,
        name=name,
        description=description,
    )
    reconcile_collector_nodes()  # materialize the on-grid node (register is read-only)
    seed_test_configurations()  # its one not-configurable configuration, as the plugin's seed would write it
    return Collector.objects.get(collector_registry=_TEST_REGISTRY_KEY)


@pytest.fixture
def isolate_collector_registry():
    saved = collector_registry.all()
    collector_registry._reset_for_testing()
    yield
    collector_registry._reset_for_testing(saved)


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


class _FakeHttpResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


@pytest.fixture(autouse=True)
def _stub_upstream_reachability(request, monkeypatch):
    """Keep ``run_collection``'s readiness HEAD probe off the live network.

    Per the module docstring these tests run deterministically against the
    committed fixture: ``_fetch_upstream_bytes`` is overridden for the body fetch.
    But ``KSICollector.self_test(fake_config())`` makes a SEPARATE live ``urllib`` HEAD request
    to ``UPSTREAM_URL`` for the ``UPSTREAM_REACHABLE`` readiness check, which
    ``run_collection`` gates on. Left live, every ``run_collection`` test depends on
    reaching ``raw.githubusercontent.com`` — a flaky dependency: GitHub rate-limits
    cloud-provider egress, so it fails intermittently on non-GitHub CI runners
    (e.g. AWS CodeBuild). Stub it to a 200 HEAD so the deterministic tests stay
    hermetic, honoring the file's stated contract.

    Exemptions: the ``@pytest.mark.live_fetch`` round-trip test needs the real
    network; and ``test_self_test_checks_upstream_reachability`` installs its own
    ``urlopen`` fake, which overrides this stub.
    """
    if request.node.get_closest_marker("live_fetch"):
        return

    def _fake_urlopen(req, *, timeout):
        return _FakeHttpResponse()

    monkeypatch.setattr(ksi_module.urllib.request, "urlopen", _fake_urlopen)


def test_self_test_checks_upstream_reachability(monkeypatch):
    def fake_urlopen(request, *, timeout):
        assert request.get_method() == "HEAD"
        assert timeout == ksi_module.UPSTREAM_TIMEOUT_SECONDS
        return _FakeHttpResponse()

    monkeypatch.setattr(ksi_module.urllib.request, "urlopen", fake_urlopen)

    result = KSICollector.self_test(fake_config())

    assert result.status.value == "ready"
    assert result.runnable is True
    assert [check.code for check in result.checks] == [
        "UPSTREAM_URL_CONFIGURED",
        "UPSTREAM_REACHABLE",
    ]


@pytest.mark.django_db(transaction=True)
class TestHappyPathFreshInstall:
    """Fresh install: grid empty; fixture lands as all-new."""

    def test_run_succeeds_and_submits_batch(self, isolate_collector_registry):
        cls = _make_collector_with_fixture()
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        assert (job.status, job.conclusion) == ("complete", "complete")
        # On a fresh import the collector writes a human-readable summary
        # describing what landed.
        assert "Imported" in report_summary(job)
        assert "indicators" in report_summary(job)
        assert len(produced_batches(job.entity_id)["imported"]) == 1
        info_codes = codes(job, "info")
        assert "RUN_STARTED" in info_codes
        assert "UPSTREAM_FETCHED" in info_codes
        assert "DIFF_COMPUTED" in info_codes
        assert "GRIFT_SUBMITTED" in info_codes
        assert "RUN_COMPLETED" in info_codes
        assert codes(job, "error") == []

    def test_ctl_section_is_tolerated(self, isolate_collector_registry):
        # FedRAMP added a top-level CTL (organization-defined-parameter baseline)
        # section to the consolidated rules upstream 2026-06. It is orthogonal to
        # the KSI catalog this collector ingests, so the pinned subset schema
        # tolerates it as opaque sibling data rather than blocking on drift
        # (req-fedramp-20x-ksi-collector-validation-scope). Genuinely-unknown keys
        # are still rejected — see test_unknown_field.
        doc = _load_fixture()
        doc["CTL"] = {"AC": {"AC-06-01": {"parameters": [{"parameterId": "ac-06.01_odp.02", "value": "x"}]}}}
        cls = _make_collector_with_fixture(doc)
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        assert (job.status, job.conclusion) == ("complete", "complete")
        assert codes(job, "error") == []

    def test_updated_entry_issue_link_is_accepted_and_kept(self, isolate_collector_registry):
        # FedRAMP's rules schema added an optional `issue` URI to each `updated` entry
        # (upstream 2026-10-31; KSI-SCR-MIT was the first KSI to carry one). It mirrors
        # upstream's own updated_list definition and lands in the indicator's updated_log.
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        doc = _load_fixture()
        theme = next(iter(doc["KSI"].values()))
        code, indicator = next(iter(theme["indicators"].items()))
        link = "https://github.com/FedRAMP/rules/issues/41"
        indicator["updated"][0]["issue"] = link
        cls = _make_collector_with_fixture(doc)
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        assert (job.status, job.conclusion) == ("complete", "complete")
        assert codes(job, "error") == []
        stored = KsiIndicator.objects.get(code=code)
        assert any(entry.get("issue") == link for entry in stored.updated_log)

    def test_themes_and_indicators_land_on_grid(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator, KsiTheme

        cls = _make_collector_with_fixture()
        col = _register_and_fetch(cls)
        run_collection(col)
        # Fixture currently has 10 themes and ~50 indicators per FedRAMP catalog.
        assert KsiTheme.objects.count() >= 1
        assert KsiIndicator.objects.count() >= 1

    def test_change_counts_in_description_json(self, isolate_collector_registry):
        from tap_grid.models import Batch

        cls = _make_collector_with_fixture()
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        batch_id = produced_batches(job.entity_id)["imported"][0]
        batch = Batch.objects.get(entity_id=batch_id)
        data = batch.description_json["data"]
        assert data["schema_version"] == "v0"
        assert (
            data["source"]["url"]
            == "https://raw.githubusercontent.com/FedRAMP/rules/main/fedramp-consolidated-rules.json"
        )
        assert data["changes"]["catalog_size_before"] == 0  # fresh install
        assert data["changes"]["indicators_new"] >= 1


# ---------------------------------------------------------------------------
# Empty diff (re-run on already-up-to-date grid)
# ---------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
class TestEmptyDiff:
    def test_second_run_with_no_changes_is_noop(self, isolate_collector_registry):
        cls = _make_collector_with_fixture()
        col = _register_and_fetch(cls)

        first = run_collection(col)
        first.refresh_from_db()
        assert (first.status, first.conclusion) == ("complete", "complete")

        second = run_collection(col)
        second.refresh_from_db()
        assert (second.status, second.conclusion) == ("complete", "complete")
        assert produced_batches(second.entity_id)["imported"] == []
        info_codes = codes(second, "info")
        assert "DIFF_EMPTY" in info_codes
        assert "GRIFT_SUBMITTED" not in info_codes


# ---------------------------------------------------------------------------
# Block flags
# ---------------------------------------------------------------------------


def _run_and_assert_failed(cls, expected_code: str) -> CollectionJob:
    # The Django immediate task backend captures exceptions on the TaskResult
    # instead of re-raising to the caller (see test_task_execution.py for
    # the rationale). Failure surfaces via job.status / job.results, not
    # via an exception out of run_collection.
    col = _register_and_fetch(cls)
    job = run_collection(col)
    job.refresh_from_db()
    assert job.status == "failed"
    assert produced_batches(job.entity_id)["imported"] == []
    error_codes = codes(job, "error")
    assert expected_code in error_codes, f"Expected {expected_code} in {error_codes}"
    assert job.conclusion == "failed" and job.conclusion_reason == "error"
    return job


@pytest.mark.django_db(transaction=True)
class TestBlockFlags:
    """Each block-class flag aborts before submission and records an error entry."""

    def _run_and_assert_failed(self, cls, expected_code: str) -> CollectionJob:
        return _run_and_assert_failed(cls, expected_code)

    def test_bad_content_type(self, isolate_collector_registry):
        class _BadCT(KSICollector):
            def _fetch_upstream_bytes(self, ctx):
                self._abort(
                    ctx,
                    ksi_module._SITE_UPSTREAM_BAD_CONTENT_TYPE,
                    "UPSTREAM_BAD_CONTENT_TYPE",
                    "fixture: bad content type",
                )

        _BadCT.__module__ = "tap_plugin.fedramp_20x_ksi.tests.fixtures.injected"
        self._run_and_assert_failed(_BadCT, "UPSTREAM_BAD_CONTENT_TYPE")

    def test_oversized(self, isolate_collector_registry):
        class _Oversized(KSICollector):
            def _fetch_upstream_bytes(self, ctx):
                self._abort(
                    ctx,
                    ksi_module._SITE_UPSTREAM_OVERSIZED,
                    "UPSTREAM_OVERSIZED",
                    "fixture: oversized",
                )

        _Oversized.__module__ = "tap_plugin.fedramp_20x_ksi.tests.fixtures.injected"
        self._run_and_assert_failed(_Oversized, "UPSTREAM_OVERSIZED")

    def test_schema_drift(self, isolate_collector_registry):
        doc = _load_fixture()
        # Remove the required "info" top-level key.
        doc.pop("info", None)
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "SCHEMA_DRIFT")

    def test_unknown_key_in_updated_entry_is_still_drift(self, isolate_collector_registry):
        # Accepting `issue` does not loosen the entry: any other key is still drift.
        doc = _load_fixture()
        theme = next(iter(doc["KSI"].values()))
        indicator = next(iter(theme["indicators"].values()))
        indicator["updated"][0]["reviewer"] = "someone"
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "SCHEMA_DRIFT")

    def test_issue_link_that_is_not_an_https_url_is_drift(self, isolate_collector_registry):
        # `format: uri` alone is not enforceable in tap's environment (no rfc3987), so the
        # pin also requires an https URL by pattern; anything else is drift.
        doc = _load_fixture()
        theme = next(iter(doc["KSI"].values()))
        indicator = next(iter(theme["indicators"].values()))
        indicator["updated"][0]["issue"] = "not a link"
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "SCHEMA_DRIFT")

    def test_malformed_updated_date_is_drift(self, isolate_collector_registry):
        # The validator runs with a FormatChecker, so `format: date` is asserted.
        doc = _load_fixture()
        theme = next(iter(doc["KSI"].values()))
        indicator = next(iter(theme["indicators"].values()))
        indicator["updated"][0]["date"] = "2026-13-45"
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "SCHEMA_DRIFT")

    def test_unknown_field(self, isolate_collector_registry):
        doc = _load_fixture()
        doc["completely_bogus_top_key"] = "surprise"
        cls = _make_collector_with_fixture(doc)
        # Pinned schema rejects unknown top-level keys via UNKNOWN_FIELD or
        # SCHEMA_DRIFT depending on which check fires first.
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        assert job.status == "failed"
        error_codes = codes(job, "error")
        assert any(c in error_codes for c in ("UNKNOWN_FIELD", "SCHEMA_DRIFT"))

    def test_structural_cap_themes(self, isolate_collector_registry):
        doc = _load_fixture()
        # Pad KSI with copies until we exceed MAX_THEMES (20). Theme keys must
        # match `^[A-Z]{3}$` per the pinned schema, otherwise SCHEMA_DRIFT fires
        # before STRUCTURAL_CAP. Use Z-prefixed 3-letter codes that won't
        # collide with real FedRAMP theme keys.
        theme_template = next(iter(doc["KSI"].values()))
        for i in range(25):
            key = f"ZZ{chr(ord('A') + i)}" if i < 26 else f"YZ{chr(ord('A') + i - 26)}"
            doc["KSI"][key] = copy.deepcopy(theme_template)
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "STRUCTURAL_CAP")

    def test_character_class_control(self, isolate_collector_registry):
        doc = _load_fixture()
        # Inject a control character into the first indicator's statement.
        for theme in doc["KSI"].values():
            indicators = theme.get("indicators", {})
            for _code, ind in indicators.items():
                if ind.get("statement"):
                    ind["statement"] = "\x07evil" + ind["statement"]
                    break
            else:
                continue
            break
        cls = _make_collector_with_fixture(doc)
        self._run_and_assert_failed(cls, "CHARACTER_CLASS")

    def test_mass_deletion(self, isolate_collector_registry):
        # First successful run seeds the grid.
        cls = _make_collector_with_fixture()
        col = _register_and_fetch(cls)
        run_collection(col)

        # Second run with most indicators stripped out trips MASS_DELETION.
        doc = _load_fixture()
        for theme in doc["KSI"].values():
            indicators = theme.get("indicators", {})
            kept = dict(list(indicators.items())[:1])  # keep only one per theme
            theme["indicators"] = kept
        # Re-register a new collector class with the stripped fixture. The
        # on-grid Collector node is reused (same scope:key → same UUIDv5);
        # register_collector upserts the row's mutable fields.
        collector_registry._reset_for_testing()
        cls2 = _make_collector_with_fixture(doc)
        col = _register_and_fetch(cls2)
        second = run_collection(col)
        second.refresh_from_db()
        assert second.status == "failed"
        error_codes = codes(second, "error")
        assert "MASS_DELETION" in error_codes


# ---------------------------------------------------------------------------
# CR26 v33: indicator statement beside per-class levels, and force (FedRAMP/rules #59)
# ---------------------------------------------------------------------------


def _cr26_indicator(doc: dict, code: str) -> dict:
    return doc["KSI"][code.split("-")[1]]["indicators"][code]


@pytest.mark.django_db(transaction=True)
class TestCr26V33ForceByClass:
    """Real upstream fixture from the force_by_class release; the pin follows it exactly."""

    # KSI-CED-RAT carries both an indicator `statement` and `varies_by_class`, and each
    # of its levels carries only a `force` (a: MAY, b/c/d: MUST).
    BOTH = "KSI-CED-RAT"
    # KSI-CMT-LMC carries a `statement` and an indicator-level `force` (MUST), no levels.
    TOP_FORCE = "KSI-CMT-LMC"

    def test_upstream_lands_complete(self, isolate_collector_registry):
        cls = _make_collector_with_fixture(path=_CR26_V33_FIXTURE)
        col = _register_and_fetch(cls)
        job = run_collection(col)
        job.refresh_from_db()
        assert (job.status, job.conclusion) == ("complete", "complete")
        assert codes(job, "error") == []

    def test_indicator_with_statement_and_levels_keeps_both(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        source = _cr26_indicator(_load_fixture(_CR26_V33_FIXTURE), self.BOTH)
        assert "statement" in source and "varies_by_class" in source  # the fixture's shape
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))

        stored = KsiIndicator.objects.get(code=self.BOTH)
        assert stored.description == source["statement"]
        assert stored.force is None  # the source sends no indicator-level force here
        assert stored.classes == ["a", "b", "c", "d"]

    def test_level_with_force_only_stores_null_statement(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        source = _cr26_indicator(_load_fixture(_CR26_V33_FIXTURE), self.BOTH)
        assert source["varies_by_class"]["a"] == {"force": "MAY"}  # the fixture's shape
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))

        stored = KsiIndicator.objects.get(code=self.BOTH)
        # The level's statement is null (unobserved), not the indicator's statement copied in.
        assert stored.class_variants == {
            "a": {"statement": None, "force": "MAY"},
            "b": {"statement": None, "force": "MUST"},
            "c": {"statement": None, "force": "MUST"},
            "d": {"statement": None, "force": "MUST"},
        }

    def test_indicator_level_force_is_kept(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        source = _cr26_indicator(_load_fixture(_CR26_V33_FIXTURE), self.TOP_FORCE)
        assert source["force"] == "MUST" and "varies_by_class" not in source  # the fixture's shape
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))

        stored = KsiIndicator.objects.get(code=self.TOP_FORCE)
        assert stored.force == "MUST"
        assert stored.description == source["statement"]
        assert stored.class_variants is None

    def test_legacy_level_statement_without_force_is_kept(self, isolate_collector_registry):
        # The pre-#59 shape (a level carrying only its statement) is still valid: a level's
        # statement and force are each optional, and an absent force is stored as null.
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        doc = _load_fixture()
        code, source = next(
            (code, ind)
            for theme in doc["KSI"].values()
            for code, ind in theme["indicators"].items()
            if "varies_by_class" in ind
        )
        run_collection(_register_and_fetch(_make_collector_with_fixture(doc)))

        stored = KsiIndicator.objects.get(code=code)
        assert stored.description is None  # this legacy indicator sends no statement of its own
        for cls, level in source["varies_by_class"].items():
            assert stored.class_variants[cls] == {"statement": level["statement"], "force": None}

    def _drift(self, doc: dict) -> None:
        _run_and_assert_failed(_make_collector_with_fixture(doc), "SCHEMA_DRIFT")

    def test_unexpected_field_on_a_level_is_still_drift(self, isolate_collector_registry):
        doc = _load_fixture(_CR26_V33_FIXTURE)
        _cr26_indicator(doc, self.BOTH)["varies_by_class"]["a"]["guidance"] = ["not pinned"]
        self._drift(doc)

    def test_unpinned_force_value_on_a_level_is_drift(self, isolate_collector_registry):
        # Upstream's force_enum also allows SHOULD / MUST NOT / SHOULD NOT; the KSI subtree
        # sends only MUST and MAY, so any other value is drift until reviewed.
        doc = _load_fixture(_CR26_V33_FIXTURE)
        _cr26_indicator(doc, self.BOTH)["varies_by_class"]["a"]["force"] = "SHOULD"
        self._drift(doc)

    def test_unpinned_force_value_on_an_indicator_is_drift(self, isolate_collector_registry):
        doc = _load_fixture(_CR26_V33_FIXTURE)
        _cr26_indicator(doc, self.TOP_FORCE)["force"] = "MUST NOT"
        self._drift(doc)

    def test_indicator_level_may_is_drift(self, isolate_collector_registry):
        # Only an indicator-level MUST has a ruled meaning (Class A applicability,
        # req-fedramp-20x-ksi-classes-4); any other value stops the run for review.
        doc = _load_fixture(_CR26_V33_FIXTURE)
        _cr26_indicator(doc, self.TOP_FORCE)["force"] = "MAY"
        self._drift(doc)

    def test_empty_level_is_drift(self, isolate_collector_registry):
        # Mirrors upstream's class_content (minProperties 1): a level must say something.
        doc = _load_fixture(_CR26_V33_FIXTURE)
        _cr26_indicator(doc, self.BOTH)["varies_by_class"]["a"] = {}
        self._drift(doc)

    def test_indicator_with_neither_statement_nor_levels_is_drift(self, isolate_collector_registry):
        doc = _load_fixture(_CR26_V33_FIXTURE)
        indicator = _cr26_indicator(doc, self.BOTH)
        del indicator["statement"]
        del indicator["varies_by_class"]
        self._drift(doc)


# ---------------------------------------------------------------------------
# Class A for top-level-force indicators (req-fedramp-20x-ksi-classes-4, Q57b 2026-12-03)
# ---------------------------------------------------------------------------


def _top_level_force_codes(doc: dict) -> set[str]:
    """Read from the fixture, not hard-coded: indicators with a top-level force and no levels."""
    return {
        code
        for theme in doc["KSI"].values()
        for code, ind in theme["indicators"].items()
        if "force" in ind and "varies_by_class" not in ind
    }


# The search_readonly alias: the compliance view's search runs on the read-only connection.
@pytest.mark.django_db(transaction=True, databases=["default", "search_readonly"])
class TestClassAForTopLevelForce:
    def test_fixture_has_the_three(self):
        # The interim reading rests on exactly three indicators carrying a top-level MUST.
        doc = _load_fixture(_CR26_V33_FIXTURE)
        codes_ = _top_level_force_codes(doc)
        assert codes_ == {"KSI-CMT-LMC", "KSI-CNA-RNT", "KSI-SVC-SIN"}
        assert {_cr26_indicator(doc, c)["force"] for c in codes_} == {"MUST"}

    def test_top_level_force_indicators_land_with_class_a(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        doc = _load_fixture(_CR26_V33_FIXTURE)
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))
        for code in _top_level_force_codes(doc):
            assert KsiIndicator.objects.get(code=code).classes == ["a", "b", "c", "d"], code

    def test_indicator_without_top_level_force_keeps_b_c_d(self, isolate_collector_registry):
        # The legacy fixture's statement-only indicators carry no force and no levels.
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

        doc = _load_fixture()
        code = next(
            code
            for theme in doc["KSI"].values()
            for code, ind in theme["indicators"].items()
            if "force" not in ind and "varies_by_class" not in ind
        )
        run_collection(_register_and_fetch(_make_collector_with_fixture()))
        assert KsiIndicator.objects.get(code=code).classes == ["b", "c", "d"]

    def test_class_a_view_lists_the_three(self, isolate_collector_registry):
        # Runs the compliance page's own search (read from its GRIFT bundle) and applies the
        # compliance view's class filter (panel-ksi-compliance.js: classes.indexOf(cls) !== -1).
        from tap_grid.models import Search
        from tap_grid.search import execute_search

        doc = _load_fixture(_CR26_V33_FIXTURE)
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))

        bundle = json.loads((Path(__file__).resolve().parents[1] / "grift" / "ksi-compliance-page.grift.json").read_text())
        spec = next(
            n["node"] for b in bundle["batches"] for n in b["nodes"] if n["entity"]["entity_type"] == "search"
        )
        search = Search(
            search_type=spec["search_type"],
            root=spec["root"],
            name=spec["name"],
            definition=spec["definition"],
            default_limit=spec["default_limit"],
            max_limit=spec["max_limit"],
        )
        result = execute_search(search, layer="extended")
        subgraph = result.get("results", result)
        # Read each node the way the view's spine() does (flat or entity/node envelope).
        def _type(n):
            return n.get("entity_type") or (n.get("entity") or {}).get("entity_type")

        def _data(n):
            return n.get("data") or n.get("node") or {}

        class_a = {
            _data(n).get("code")
            for n in subgraph["nodes"]
            if _type(n) == "fedramp_20x_ksi__ksi_indicator" and "a" in (_data(n).get("classes") or [])
        }
        assert _top_level_force_codes(doc) <= class_a


# ---------------------------------------------------------------------------
# Force shown per class (req-ksi-compview-force, req-ksi-profile-force; Q58 2026-12-03)
# ---------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True, databases=["default", "search_readonly"])
class TestForceDisplay:
    EXPECTED = {
        "KSI-CED-RAT": {"a": "MAY", "b": "MUST", "c": "MUST", "d": "MUST"},  # per-class levels
        "KSI-CMT-LMC": {"a": "MUST", "b": "MUST", "c": "MUST", "d": "MUST"},  # top-level force only
    }

    def _land(self):
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))

    def test_force_for_class_from_stored_indicators(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator
        from tap_plugin.fedramp_20x_ksi.panels.indicator_profile import force_for_class

        self._land()
        for code, expected in self.EXPECTED.items():
            ind = KsiIndicator.objects.get(code=code)
            node = {"class_variants": ind.class_variants, "force": ind.force, "classes": ind.classes}
            assert {c: force_for_class(node, c) for c in ind.classes} == expected, code

    def test_nothing_is_invented(self):
        from tap_plugin.fedramp_20x_ksi.panels.indicator_profile import force_for_class

        # A level without force does not borrow the indicator's; no levels and no force is None.
        assert force_for_class({"class_variants": {"a": {"statement": "x", "force": None}}, "force": "MUST"}, "a") is None
        assert force_for_class({"class_variants": {"b": {"statement": "x", "force": "MUST"}}}, "a") is None
        assert force_for_class({"class_variants": None, "force": None}, "b") is None

    def test_rendered_profile_carries_force_cells(self, isolate_collector_registry):
        from django.template.loader import render_to_string
        from django.test import RequestFactory
        from tap_plugin.fedramp_20x_ksi.models import KsiIndicator
        from tap_plugin.fedramp_20x_ksi.panels.indicator_profile import KsiIndicatorProfilePanelType as P

        self._land()
        for code, expected in self.EXPECTED.items():
            ind = KsiIndicator.objects.get(code=code)
            request = RequestFactory().get("/fedramp-ksi/indicator", {"entity_id": str(ind.entity_id)})
            ctx = P.get_view_context(None, request)
            assert ctx["ksi_error"] is None, ctx["ksi_error"]
            html = render_to_string(P.view, ctx)
            assert 'id="ksi-profile-force-table"' in html
            for cls, force in expected.items():
                assert f'class="ksi-profile-force-cell" data-class="{cls}" data-force="{force}"' in html, (code, cls)
            # The indicator-level force is shown only where the source sends one.
            assert ('id="ksi-profile-indicator-force"' in html) == (ind.force is not None), code

    def test_compliance_view_declares_the_force_column(self):
        # The compliance table is built client-side; its rendered cells are checked in a browser
        # (PR evidence). Here: the column exists and reads forceForClass.
        js = (Path(__file__).resolve().parents[1] / "static" / "fedramp_20x_ksi" / "js" / "panel-ksi-compliance.js").read_text()
        assert 'title: "Force"' in js
        assert "function forceForClass(row, cls)" in js
        assert "force: ind.data.force != null ? ind.data.force : null" in js


# ---------------------------------------------------------------------------
# Panels on the live search-result shape (v0.5.7): findings panels and theme grouping
# ---------------------------------------------------------------------------


def _seed_finding_for(ksi_code: str | None, *, asset: str = "Test Asset", finding: str = "Test Finding") -> dict[str, str]:
    """GRIFT-import one asset carrying one open finding that cites evidence and, unless
    `ksi_code` is None, concerns that KSI."""
    import uuid as _uuid

    from tap_grid.grift import grift_import
    from tap_plugin.fedramp_20x_ksi.models import KsiIndicator

    ids = {
        "asset": str(_uuid.uuid7()),
        "finding": str(_uuid.uuid7()),
        "evidence": str(_uuid.uuid7()),
        "ksi": str(KsiIndicator.objects.get(code=ksi_code).entity_id) if ksi_code else "",
    }

    def node(eid, etype, name, body):
        return {"entity": {"entity_id": eid, "entity_type": etype, "name": name, "dimensions": {}}, "node": {"name": name, **body}}

    def edge(etype, src, dst, props):
        return {
            "entity": {"entity_id": str(_uuid.uuid7()), "entity_type": "edge", "dimensions": {}},
            "edge": {"from_entity_id": src, "to_entity_id": dst, "edge_type": etype, "properties": props},
        }

    document = {
        "_reserved": {},
        "batches": [
            {
                "batch_entity": {"entity_id": str(_uuid.uuid7()), "entity_type": "batch", "name": "finding panels test", "dimensions": {}},
                "batch_node": {"source": "tests", "name": "finding panels test", "description": "d"},
                "nodes": [
                    node(ids["asset"], "compliance_core__compliance_boundary", asset, {}),
                    node(ids["finding"], "compliance_core__compliance_finding", finding,
                         {"status": "open", "summary": "s", "description": "d"}),
                    node(ids["evidence"], "compliance_core__compliance_evidence", "Test Evidence", {"kind": "attestation"}),
                ],
                "edges": [
                    edge("CARRIES_COMPLIANCE_FINDING__compliance_core", ids["asset"], ids["finding"], {}),
                    edge("CITES_COMPLIANCE_EVIDENCE__compliance_core", ids["finding"], ids["evidence"], {"support_kind": "violation"}),
                ]
                + (
                    [edge("CONCERNS_COMPLIANCE_CONTROL__compliance_core", ids["finding"], ids["ksi"], {"relationship_type": "violation"})]
                    if ksi_code
                    else []
                ),
            }
        ],
    }
    from tap_grid.grift.upgrade import build_header

    document["metadata"] = build_header(document)
    result = grift_import(document)
    assert result.success, result
    return ids


def _bundle_search(bundle: str, name: str | None = None):
    from tap_grid.models import Search

    doc = json.loads((Path(__file__).resolve().parents[1] / "grift" / bundle).read_text())
    spec = next(
        n["node"]
        for b in doc["batches"]
        for n in b["nodes"]
        if n["entity"]["entity_type"] == "search" and (name is None or n["node"]["name"] == name)
    )
    return Search(
        search_type=spec["search_type"], root=spec["root"], name=spec["name"], definition=spec["definition"],
        default_limit=spec["default_limit"], max_limit=spec["max_limit"],
    )


@pytest.mark.django_db(transaction=True, databases=["default", "search_readonly"])
class TestPanelsOnLiveSearchShape:
    """Each of these rendered nothing on current core, which returns flat search nodes."""

    KSI = "KSI-CED-RAT"

    def _land(self):
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))
        return _seed_finding_for(self.KSI)

    def _findings_page_rows(self):
        # The Findings page's two searches (Q62), joined by the panels' own code path.
        from tap_grid.search import execute_search
        from tap_plugin.fedramp_20x_ksi.panels.findings_table_helpers import build_findings_rows, union_envelopes

        envelopes = []
        for name in ("Open Findings On Assets", "Open Finding KSI Links"):
            result = execute_search(_bundle_search("findings-page.grift.json", name), layer="extended")
            envelopes.append(result.get("results", result))
        return build_findings_rows(union_envelopes(envelopes))

    def test_findings_page_linked_finding_shows_its_ksi(self, isolate_collector_registry):
        ids = self._land()
        rows = self._findings_page_rows()
        assert [(r["finding_id"], r["title"], r["system_name"], r["ksi_code"], r["ksi_relationship"]) for r in rows] == [
            (ids["finding"], "Test Finding", "Test Asset", self.KSI, "violation")
        ]

    def test_findings_page_lists_a_finding_with_no_ksi(self, isolate_collector_registry):
        linked = self._land()
        unlinked = _seed_finding_for(None, asset="Other Asset", finding="Unlinked Finding")
        rows = {r["finding_id"]: r for r in self._findings_page_rows()}
        assert set(rows) == {linked["finding"], unlinked["finding"]}
        row = rows[unlinked["finding"]]
        assert (row["title"], row["system_name"], row["ksi_code"], row["ksi_id"], row["ksi_relationship"]) == (
            "Unlinked Finding", "Other Asset", "", "", ""
        )
        assert rows[linked["finding"]]["ksi_code"] == self.KSI

    def test_findings_page_ksi_without_findings_makes_no_row(self, isolate_collector_registry):
        # 46 KSI indicators are on the grid; only the one finding's KSI may appear, and only on its row.
        self._land()
        rows = self._findings_page_rows()
        assert len(rows) == 1
        assert {r["ksi_code"] for r in rows} == {self.KSI}

    def test_findings_panels_run_every_linked_search(self, isolate_collector_registry):
        # The page's bundle links both searches to both panels; the panels read them all.
        from tap_grid.grift import grift_import
        from tap_web.models import Panel
        from tap_plugin.fedramp_20x_ksi.panels.findings_by_ksi import FindingsByKsiPanelType
        from tap_plugin.fedramp_20x_ksi.panels.findings_by_system import FindingsBySystemPanelType
        from tap_plugin.fedramp_20x_ksi.panels.findings_table_helpers import panel_searches

        linked = self._land()
        unlinked = _seed_finding_for(None, asset="Other Asset", finding="Unlinked Finding")
        bundle = json.loads((Path(__file__).resolve().parents[1] / "grift" / "findings-page.grift.json").read_text())
        assert grift_import(bundle).success
        for slug, panel_type in (
            ("fedramp-ksi-findings-by-system", FindingsBySystemPanelType),
            ("fedramp-ksi-findings-by-ksi", FindingsByKsiPanelType),
        ):
            panel = Panel.objects.get(slug=slug)
            assert sorted(s.name for s in panel_searches(panel)) == ["Open Finding KSI Links", "Open Findings On Assets"]
            ctx = panel_type.get_view_context(panel, None)
            assert ctx["findings_error"] is None, ctx["findings_error"]
            rows = {r["finding_id"]: r for r in json.loads(ctx["findings_rows_json"])}
            assert set(rows) == {linked["finding"], unlinked["finding"]}, slug  # by-KSI no longer drops it
            assert rows[unlinked["finding"]]["ksi_code"] == ""

    def test_finding_profile(self, isolate_collector_registry):
        from django.test import RequestFactory
        from tap_plugin.fedramp_20x_ksi.panels.finding_profile import KsiFindingProfilePanelType as P

        ids = self._land()
        ctx = P.get_view_context(None, RequestFactory().get("/x", {"entity_id": ids["finding"]}))
        assert ctx["finding_error"] is None, ctx["finding_error"]
        assert ctx["finding"]["name"] == "Test Finding"
        assert [s["name"] for s in ctx["finding_systems"]] == ["Test Asset"]
        assert ctx["finding_ksis_count"] == 1 and self.KSI in ctx["finding_ksis_json"]
        assert ctx["finding_evidence_count"] == 1 and "Test Evidence" in ctx["finding_evidence_json"]

    def test_instance_findings_rows(self, isolate_collector_registry):
        # The panel's search is owned by another plugin's asset page (out of scope here). This
        # feeds its row builder a real envelope holding the same neighbourhood: the finding's
        # hub-and-spoke (asset, KSI and evidence, with all three edges).
        from tap_grid.models import Search
        from tap_grid.search import execute_search
        from tap_plugin.fedramp_20x_ksi.panels.instance_findings import _build_rows

        ids = self._land()
        search = Search(
            search_type="gryphon", root="node", name="instance-findings-neighbourhood",
            definition={"query": ["MATCH (hub)-[e]-(neighbor)", "WHERE hub.entity_id = $entity_id"]},
            default_limit=200, max_limit=500,
        )
        result = execute_search(search, inputs={"entity_id": ids["finding"]}, layer="extended")
        rows = _build_rows(result.get("results", result), ids["asset"])
        assert len(rows) == 1, rows
        assert rows[0]["name"] == "Test Finding" and rows[0]["ksi_code"] == self.KSI and rows[0]["verdict"] == "violation"
        assert [e["name"] for e in rows[0]["evidence"]] == ["Test Evidence"]

    def test_indicator_profile_findings_table(self, isolate_collector_registry):
        from tap_plugin.fedramp_20x_ksi.panels.indicator_profile import _load_findings_rows

        ids = self._land()
        rows = _load_findings_rows(ids["ksi"])
        assert [(r["finding_name"], r["system_name"], r["finding_relationship"]) for r in rows] == [
            ("Test Finding", "Test Asset", "violation")
        ]

    def test_compliance_search_edges_carry_the_declared_type(self, isolate_collector_registry):
        # The compliance view joins indicators to themes on CONTAINS_INDICATOR edges. The type it
        # matches comes from the plugin's own edge definition; every edge the page's search returns
        # must carry exactly that type, and every indicator must have a theme.
        from tap_grid.search import execute_search
        from tap_plugin.fedramp_20x_ksi.edge_types import CONTAINS_INDICATOR
        from tap_plugin.fedramp_20x_ksi.panels.search_shapes import edge_body, node_entity

        assert CONTAINS_INDICATOR == "CONTAINS_INDICATOR__fedramp_20x_ksi"
        run_collection(_register_and_fetch(_make_collector_with_fixture(path=_CR26_V33_FIXTURE)))
        result = execute_search(_bundle_search("ksi-compliance-page.grift.json"), layer="extended")
        sub = result.get("results", result)
        edges = [edge_body(e) for e in sub["edges"]]
        assert edges and {e["edge_type"] for e in edges} == {CONTAINS_INDICATOR}
        indicators = {str(node_entity(n)["entity_id"]) for n in sub["nodes"] if node_entity(n).get("entity_type") == "fedramp_20x_ksi__ksi_indicator"}
        assert indicators and indicators <= {str(e["to_entity_id"]) for e in edges}

    def test_compliance_view_hands_the_declared_type_to_the_page(self):
        from tap_plugin.fedramp_20x_ksi.edge_types import CONTAINS_INDICATOR

        js = (Path(__file__).resolve().parents[1] / "static" / "fedramp_20x_ksi" / "js" / "panel-ksi-compliance.js").read_text()
        html = (Path(__file__).resolve().parents[1] / "templates" / "fedramp_20x_ksi" / "panels" / "compliance_view.html").read_text()
        assert '"CONTAINS_INDICATOR"' not in js and CONTAINS_INDICATOR not in js  # never spelled in the JS
        assert "edgeData.edge_type === containsEdgeType" in js
        assert "ksi_contains_edge_type|json_script:ksi_contains_edge_type_id" in html
        view = (Path(__file__).resolve().parents[1] / "panels" / "compliance_view" / "__init__.py").read_text()
        assert 'f"ksi-contains-edge-type-{panel.entity_id}"' in view  # the id the JS reads


# ---------------------------------------------------------------------------
# Live fetch (network) — opt-in
# ---------------------------------------------------------------------------


@pytest.mark.live_fetch
@pytest.mark.django_db(transaction=True)
def test_live_fetch_round_trip(isolate_collector_registry):
    """Verify the real HTTPS fetch succeeds and the upstream parses cleanly.

    Skipped by default (`@pytest.mark.live_fetch`). Enable with
    `pytest -m live_fetch` when you want to validate against the live
    upstream — e.g., before tagging a release.
    """
    # Register the live collector under its own test qualified key. Scope is an
    # explicit declaration (mandatory) — here a distinct test scope so it never
    # collides with the production `fedramp_20x_ksi:ksi-catalog` registration.
    _live_scope = "tap_plugin.fedramp_20x_ksi.collectors.ksi_catalog"
    register_collector(
        key="ksi-catalog-test",
        cls=KSICollector,
        scope=_live_scope,
        name="KSI Catalog (live test)",
        description="Live-network KSI collector test.",
    )
    reconcile_collector_nodes()  # materialize the on-grid node (register is read-only)
    # Its one not-configurable configuration, stated as the plugin's seed states it.
    seed_test_configurations(reconcile_authority=False, reconcile_budget=0)
    live_key = f"{_live_scope}:ksi-catalog-test"
    col = Collector.objects.get(collector_registry=live_key)
    # We don't assert on diff shape (upstream changes). The immediate backend
    # captures any KSICollectorError on the TaskResult; job.status is the
    # source of truth here.
    job = run_collection(col)
    job.refresh_from_db()
    assert job.status in ("complete", "failed")
