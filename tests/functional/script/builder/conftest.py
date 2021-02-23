import pytest
from ..util import assert_graph_matches_def


@pytest.fixture
def build_graph_matcher(builder):
    def matcher(script, reference_graph):
        builder.build(script)
        assert_graph_matches_def(builder.graph, reference_graph)

    return matcher
