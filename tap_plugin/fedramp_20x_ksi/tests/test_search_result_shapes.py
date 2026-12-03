"""The shared search-result reader (panels/search_shapes.py) reads both shapes, failing closed otherwise."""

from __future__ import annotations

from tap_plugin.fedramp_20x_ksi.panels.search_shapes import edge_body, node_body, node_entity

ENVELOPED = {"entity": {"entity_id": "e1", "entity_type": "t"}, "node": {"code": "X"}}
FLAT = {"entity_id": "e1", "entity_type": "t", "data": {"code": "X"}}


def test_enveloped_node():
    assert node_entity(ENVELOPED) == {"entity_id": "e1", "entity_type": "t"}
    assert node_body(ENVELOPED) == {"code": "X"}


def test_flat_node():
    assert node_entity(FLAT)["entity_id"] == "e1"
    assert node_body(FLAT) == {"code": "X"}


def test_envelope_never_falls_back_to_data():
    # An enveloped node with an empty body does not borrow a stray `data`.
    assert node_body({"entity": {"entity_id": "e1"}, "node": {}, "data": {"code": "Y"}}) == {}


def test_neither_shape_reads_empty():
    assert node_entity({"name": "x"}) == {}
    assert node_body({"name": "x", "data": {"code": "Y"}}) == {}
    assert node_entity({"entity": "not-a-dict", "entity_id": "e1"}) == {}


def test_edges():
    assert edge_body({"edge": {"edge_type": "E", "to_entity_id": "e1"}})["edge_type"] == "E"
    assert edge_body({"edge_type": "E", "to_entity_id": "e1"})["to_entity_id"] == "e1"
    assert edge_body({"edge": None, "edge_type": "E"}) == {}
    assert edge_body({"to_entity_id": "e1"}) == {}
