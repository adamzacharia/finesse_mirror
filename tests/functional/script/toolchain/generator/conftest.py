import pytest
from finesse.script.generator import (
    KatUncompiler,
    KatUnbuilder,
    KatUnparser,
    KatUntokenizer,
)
from finesse.script.graph import KatGraph


@pytest.fixture
def uncompiler(spec):
    return KatUncompiler(spec=spec)


@pytest.fixture
def unbuilder():
    return KatUnbuilder()


@pytest.fixture
def unparser():
    return KatUnparser()


@pytest.fixture
def untokenizer():
    return KatUntokenizer()


@pytest.fixture
def graph(spec):
    return KatGraph()
