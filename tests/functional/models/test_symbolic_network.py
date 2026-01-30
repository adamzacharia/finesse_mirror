from networkx.readwrite import json_graph

import finesse

REF_GRAPH = {
    "directed": True,
    "multigraph": False,
    "graph": [],
    "nodes": [
        {"id": "m1.phi"},
        {"id": "m1.L"},
        {"id": "m1.T"},
        {"id": "m1.R"},
        {"id": "Y"},
        {"id": "X"},
        {"id": "Z"},
    ],
    "adjacency": [
        [],
        [],
        [{"id": "m1.L"}, {"id": "m1.R"}],
        [{"id": "m1.L"}],
        [{"id": "X"}],
        [{"id": "m1.phi"}, {"id": "m1.T"}],
        [{"id": "m1.phi"}],
    ],
}


def test_symbolic_network():
    model = finesse.Model(
        """
    var Y 0.5
    var X Y
    var Z 10
    m m1 R=1-m1.T T=X phi=X+Z
    """
    )
    assert json_graph.adjacency_data(model.symbolic_network) == REF_GRAPH
