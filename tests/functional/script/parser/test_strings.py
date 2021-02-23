import pytest
from finesse.script.containers import KatScript, KatElement, KatArgument
from ..util import NAME, STRING, SPACE
from ..data import STRINGS


@pytest.mark.parametrize("string,_", STRINGS)
def test_string(parser, string, _):
    assert parser.parse(f"fake_element el1 {string}") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[KatArgument(value=STRING(1, 18, string), extra=[])],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )
