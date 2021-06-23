from functools import partial
import pytest
from finesse.symbols import OPERATORS, FUNCTIONS


@pytest.fixture
def compiler(monkeypatch, compiler, model):
    monkeypatch.setattr(compiler, "compile", partial(compiler.compile, model=model))
    return compiler


@pytest.fixture
def model_matcher(compiler, model):
    def matcher(script, elements):
        compiler.compile(script)
        # Just check names for simplicity.
        assert set(
            element.name
            for element in model.elements.values()
            if element.name != "fsig"
        ) == set(element.name for element in elements)

    return matcher


@pytest.fixture
def finesse_binop_add():
    return OPERATORS["__add__"]


@pytest.fixture
def finesse_binop_sub():
    return OPERATORS["__sub__"]


@pytest.fixture
def finesse_binop_mul():
    return OPERATORS["__mul__"]


@pytest.fixture
def finesse_unop_neg():
    return FUNCTIONS["neg"]
