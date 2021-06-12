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


@pytest.mark.parametrize("keyword_defaults", (True, False))
def test_port(unbuilder, fake_element_cls, fake_detector_cls, model, keyword_defaults):
    model.add(fake_element_cls("myel1"))
    model.add(fake_detector_cls("mydet1", target=model.myel1.p1))
    script = unbuilder.unbuild(model, keyword_defaults=keyword_defaults)
    defaults = " a=none b=none" if keyword_defaults else ""
    assert script == dedent_multiline(
        f"""
        fake_element myel1{defaults}
        fake_detector mydet1 target=myel1.p1
        """
    )


@pytest.mark.parametrize("keyword_defaults", (True, False))
def test_node(unbuilder, fake_element_cls, fake_detector_cls, model, keyword_defaults):
    model.add(fake_element_cls("myel1"))
    model.add(fake_detector_cls("mydet1", target=model.myel1.p1.o))
    script = unbuilder.unbuild(model, keyword_defaults=keyword_defaults)
    defaults = " a=none b=none" if keyword_defaults else ""
    assert script == dedent_multiline(
        f"""
        fake_element myel1{defaults}
        fake_detector mydet1 target=myel1.p1.o
        """
    )
