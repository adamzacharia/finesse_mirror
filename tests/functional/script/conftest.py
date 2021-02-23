import pytest
from finesse.script.tokenizer import KatTokenizer
from finesse.script.parser import KatParser
from finesse.script.builder import KatBuilder
from finesse.script.graph import KatGraph
from finesse.script.generator import KatUnbuilder, KatUnparser, KatUntokenizer
from .util import EmptyTestSpec


@pytest.fixture
def spec():
    """Kat spec with no registered elements, commands, etc."""
    return EmptyTestSpec()


@pytest.fixture
def tokenizer():
    return KatTokenizer(raise_exceptions=True)


@pytest.fixture
def parser():
    return KatParser()


@pytest.fixture
def builder(spec):
    return KatBuilder(spec=spec)


@pytest.fixture
def graph(spec):
    return KatGraph()


@pytest.fixture
def unbuilder():
    return KatUnbuilder()


@pytest.fixture
def unparser():
    return KatUnparser()


@pytest.fixture
def untokenizer():
    return KatUntokenizer()
