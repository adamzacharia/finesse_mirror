import pytest
from finesse.script.builder import KatBuilder
from ....diff import assert_graph_matches_def


@pytest.fixture
def builder(spec):
    return KatBuilder(spec=spec)


@pytest.fixture
def build_graph_matcher(builder):
    def matcher(script, reference_graph):
        builder.build(script)
        assert_graph_matches_def(builder.graph, reference_graph)

    return matcher
