import pytest
from finesse.script.containers import KatScript, KatElement
from testutils.tokens import NAME, BOOLEAN, SPACE
from testutils.data import BOOLEANS


@pytest.mark.parametrize("data", BOOLEANS)
def test_boolean(parser, data):
    assert parser.parse(f"fake_element el1 {data.script}") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[BOOLEAN(1, 18, data.script)],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )
