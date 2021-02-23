from functools import partial
import pytest
from .util import FakeModel


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def builder(monkeypatch, builder, model):
    monkeypatch.setattr(builder, "build", partial(builder.build, model=model))
    return builder


@pytest.fixture
def model_matcher(builder, model):
    def matcher(script, items, semaphores):
        builder.build(script)
        # Topological ordering in the compiler can change the ordering so we compare sets.
        assert frozenset(model.items) == frozenset(items)
        assert frozenset(model.semaphores) == frozenset(semaphores)

    return matcher
