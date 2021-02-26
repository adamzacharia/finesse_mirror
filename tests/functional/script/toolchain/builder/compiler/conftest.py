from functools import partial
import pytest


@pytest.fixture
def builder(monkeypatch, builder, model):
    monkeypatch.setattr(builder, "build", partial(builder.build, model=model))
    return builder


@pytest.fixture
def model_matcher(builder, model):
    def matcher(script, elements, semaphores):
        builder.build(script)
        # Just check names for simplicity.
        assert set(
            element.name
            for element in model.elements.values()
            if element.name != "fsig"
        ) == set(element.name for element in elements)
        assert frozenset(model.semaphores) == frozenset(semaphores)

    return matcher
