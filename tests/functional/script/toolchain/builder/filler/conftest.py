from functools import partial
import pytest


@pytest.fixture
def builder(monkeypatch, builder):
    monkeypatch.setattr(
        builder, "build", partial(builder.build, resolve=False, compile_=False)
    )
    return builder
