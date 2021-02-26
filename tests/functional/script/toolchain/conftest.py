import pytest
from finesse.model import Model
from finesse.element import ModelElement
from finesse.parameter import model_parameter, Rebuild
from finesse.script.spec import BaseSpec


@pytest.fixture
def spec():
    """Kat spec with no registered elements, commands, etc.

    The spec is shared by builder and generator tests.
    """

    class EmptyTestSpec(BaseSpec):
        """Empty specification class, used by tests."""

    return EmptyTestSpec()


@pytest.fixture
def model():
    # Create a special semaphores attribute that functions can store data in; useful for tests.
    class FakeModel(Model):
        def __init__(self, *args, **kwargs):
            self.semaphores = []
            super().__init__(*args, **kwargs)

    return FakeModel()


@pytest.fixture
def fake_element_cls():
    @model_parameter("a", "Fake Parameter A", None, Rebuild.PlaneWave)
    @model_parameter("b", "Fake Parameter B", None, Rebuild.PlaneWave)
    class FakeElement(ModelElement):
        """A fake element."""

        def __init__(self, name, a=None, b=None):
            super().__init__(name)
            self.a = a
            self.b = b

    return FakeElement
