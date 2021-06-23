import pytest
from ......util import dedent_multiline


@pytest.fixture
def fake_detector_cls(fake_element_cls):
    class FakeDetector(fake_element_cls):
        def __init__(self, name, target):
            super().__init__(name)
            self.target = target

    return FakeDetector


@pytest.fixture
def spec(spec, fake_element_adapter_factory, fake_element_cls):
    spec.register_element(fake_element_adapter_factory(fake_element_cls))
    spec.register_element(
        fake_element_adapter_factory(fake_detector_cls, "fake_detector")
    )
    return spec


def test_port(unbuilder, fake_element_cls, fake_detector_cls, model):
    model.add(fake_element_cls("myel"))
    model.add(fake_detector_cls("mydet", target=model.myel1.p1))
    script = unbuilder.unbuild(model)
    assert script == dedent_multiline(
        """
        fake_element myel
        fake_detector mydet target=myel.p1
        """
    )


def test_node(unbuilder, fake_element_cls, fake_detector_cls, model):
    model.add(fake_element_cls("myel"))
    model.add(fake_detector_cls("mydet", target=model.myel1.p1.o))
    script = unbuilder.unbuild(model)
    assert script == dedent_multiline(
        """
        fake_element myel
        fake_detector mydet target=myel.p1.o
        """
    )
