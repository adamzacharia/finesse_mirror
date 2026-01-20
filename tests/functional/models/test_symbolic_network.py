import finesse
import json

from pathlib import Path
from networkx.readwrite import json_graph


def test_symbolic_network():
    model = finesse.Model()
    model.parse(
        """\
    var Y 0.5
    var X Y
    var Z 10
    m m1 R=1-m1.T T=X phi=X+Z
        """
    )
    with open(Path(__file__).parent / "symbolic_network.json") as f:
        ref = json.load(f)

    assert json_graph.adjacency_data(model.symbolic_network) == ref
