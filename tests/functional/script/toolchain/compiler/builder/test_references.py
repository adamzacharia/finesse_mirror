import pytest
from finesse.warnings import KeywordUsedWarning
from testutils.text import dedent_multiline


# Element with a default model parameter.
@pytest.fixture
def fake_default_value_element_cls(fake_element_cls, fake_float_parameter):
    @fake_float_parameter("value", "Fake Parameter", is_default=True)
    class FakeDefaultModelParameterElement(fake_element_cls):
        def __init__(self, name, value):
            super().__init__(name)
            self.value = value

    return FakeDefaultModelParameterElement


# Override default element to take one argument.
@pytest.fixture
def fake_element_oneparam_cls(fake_element_cls):
    class FakeElement(fake_element_cls):
        def __init__(self, name, a):
            super().__init__(name)
            self.a = a

    return FakeElement


@pytest.fixture
def spec(
    spec,
    set_spec_constructs,
    fake_element_adapter_factory,
    fake_element_oneparam_cls,
    fake_default_value_element_cls,
    finesse_binop_mul,
):
    spec.register_element(fake_element_adapter_factory(fake_element_oneparam_cls))
    spec.register_element(
        fake_element_adapter_factory(
            fake_default_value_element_cls, "fake_default_element"
        )
    )
    # Have to use real Finesse operator here because the builder matches against Finesse
    # operations.
    set_spec_constructs("binary_operators", {"*": finesse_binop_mul})
    set_spec_constructs("keywords", {"KEYWORD"})

    return spec


def test_element_name_overrides_keyword(compiler):
    """Elements that have the same name as keywords are allowed to be referenced within
    expressions."""
    with pytest.warns(KeywordUsedWarning):
        model = compiler.compile(
            dedent_multiline(
                """
                fake_default_element KEYWORD value=2
                fake_element myel a=KEYWORD*2
                """
            )
        )

    assert model.KEYWORD.value == 2
    assert model.myel.a == 4
