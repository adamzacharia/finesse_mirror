import pytest
from ......util import dedent_multiline


@pytest.fixture
def unbuilder(unbuilder, fake_element_cls, fake_detector_cls):
    unbuilder.spec.register_element(
        ("fake_element",), {"setter": fake_element_cls, "getter": fake_element_cls}
    )
    unbuilder.spec.register_element(
        ("fake_detector",), {"setter": fake_detector_cls, "getter": fake_detector_cls}
    )
    return unbuilder


def test_port(unbuilder, fake_element_cls, fake_detector_cls, model):
    model.add(fake_element_cls("myel1"))
    model.add(fake_detector_cls("mydet1", target=model.myel1.p1))
    assert unbuilder.unbuild(model) == dedent_multiline(
        """
        fake_element myel1 a=none b=none
        fake_detector mydet1 target=myel1.p1
        """
    )


def test_node(unbuilder, fake_element_cls, fake_detector_cls, model):
    model.add(fake_element_cls("myel1"))
    model.add(fake_detector_cls("mydet1", target=model.myel1.p1.o))
    assert unbuilder.unbuild(model) == dedent_multiline(
        """
        fake_element myel1 a=none b=none
        fake_detector mydet1 target=myel1.p1.o
        """
    )
