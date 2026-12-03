"""The shared search-result reader (panels/search_shapes.py) reads both shapes, failing closed otherwise.

The flat shapes are the ones tap_grid/grift/subgraph.py serializes: a node or edge is its spine
surface at the top level plus a `data` lane; an edge's endpoints, type and properties are in
`data` (`_build_edge_data_lane`); a lite edge is the spine surface only.
"""

from __future__ import annotations

from tap_plugin.fedramp_20x_ksi.panels.search_shapes import edge_body, node_body, node_entity

ENVELOPED = {"entity": {"entity_id": "e1", "entity_type": "t"}, "node": {"code": "X"}}
FLAT = {"entity_id": "e1", "entity_type": "t", "name": "X", "dimensions": {}, "data": {"entity_id": "e1", "code": "X"}}

EDGE_DATA = {
    "entity_id": "x1",
    "name": "a --[E]--> b",
    "from_entity_id": "a",
    "to_entity_id": "b",
    "edge_type": "E",
    "properties": {"k": "v"},
}
# serialize_edge_full: build_spine_surface(edge.entity) + {"data": _build_edge_data_lane(edge)}
FLAT_EDGE = {"entity_id": "x1", "entity_type": "edge", "name": "a --[E]--> b", "dimensions": {}, "data": EDGE_DATA}
# serialize_edge_lite: the spine surface only
LITE_EDGE = {"entity_id": "x1", "entity_type": "edge", "name": "a --[E]--> b", "dimensions": {}}


def test_enveloped_node():
    assert node_entity(ENVELOPED) == {"entity_id": "e1", "entity_type": "t"}
    assert node_body(ENVELOPED) == {"code": "X"}


def test_flat_node():
    assert node_entity(FLAT)["entity_id"] == "e1"
    assert node_body(FLAT)["code"] == "X"


def test_envelope_never_falls_back_to_data():
    # An enveloped node with an empty body does not borrow a stray `data`.
    assert node_body({"entity": {"entity_id": "e1"}, "node": {}, "data": {"code": "Y"}}) == {}


def test_neither_shape_reads_empty():
    assert node_entity({"name": "x"}) == {}
    assert node_body({"name": "x", "data": {"code": "Y"}}) == {}
    assert node_entity({"entity": "not-a-dict", "entity_id": "e1"}) == {}


def test_enveloped_edge():
    assert edge_body({"entity": {"entity_id": "x1"}, "edge": EDGE_DATA}) == EDGE_DATA
    assert edge_body({"edge": None}) == {}


def test_flat_edge_reads_the_data_lane():
    body = edge_body(FLAT_EDGE)
    assert (body["from_entity_id"], body["to_entity_id"], body["edge_type"]) == ("a", "b", "E")
    assert body["properties"] == {"k": "v"}


def test_flat_edge_never_reads_top_level_endpoint_keys():
    # Endpoints come only from `data`; top-level look-alikes are ignored.
    assert edge_body({"entity_id": "x1", "edge_type": "E", "from_entity_id": "a", "to_entity_id": "b"}) == {}


def test_lite_edge_and_unknown_shapes_read_empty():
    assert edge_body(LITE_EDGE) == {}
    assert edge_body({"to_entity_id": "e1"}) == {}
