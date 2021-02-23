import pytest
from finesse.script.containers import KatScript, KatElement, KatArgument
from ..util import NAME, BOOLEAN, SPACE


@pytest.mark.parametrize("value", ("true", "false"))
def test_boolean(parser, value):
    assert parser.parse(f"fake_element el1 {value}") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[KatArgument(value=BOOLEAN(1, 18, value), extra=[])],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )
