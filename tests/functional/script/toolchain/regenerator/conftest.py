import pytest
from finesse.script.compiler import KatCompiler
from finesse.script.generator import KatUnbuilder


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)


@pytest.fixture
def regenerate(spec):
    unbuilder = KatUnbuilder(spec=spec)

    def _(model):
        return unbuilder.unbuild(model, ref_graph=model.syntax_graph)

    return _
