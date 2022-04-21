import pytest
from finesse.script.exceptions import KatSyntaxError
from testutils.text import escape_full


# Override default element to take one argument.
@pytest.fixture
def fake_element_cls(fake_element_cls):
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
    fake_element_cls,
    finesse_binop_mul,
):
    spec.register_element(fake_element_adapter_factory(fake_element_cls))
    # Have to use real Finesse operator here because the builder matches against Finesse
    # operations.
    set_spec_constructs("binary_operators", {"*": finesse_binop_mul})
    set_spec_constructs("keywords", {"KEYWORD"})

    return spec


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            "fake_element myel1 KEYWORD*2",
            "\nline 1: expressions cannot contain keywords\n"
            "-->1: fake_element myel1 KEYWORD*2\n"
            "                         ^^^^^^^",
        ),
    ),
)
def test_keyword_not_allowed_in_expression(compiler, script, error):
    with pytest.raises(KatSyntaxError, match=escape_full(error)):
        compiler.compile(script)
