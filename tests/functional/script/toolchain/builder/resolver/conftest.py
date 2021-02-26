from functools import partial
import pytest


@pytest.fixture
def builder(monkeypatch, builder):
    monkeypatch.setattr(
        builder, "build", partial(builder.build, resolve=True, compile_=False)
    )
    return builder
