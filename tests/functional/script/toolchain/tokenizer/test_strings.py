import pytest
from finesse.script.exceptions import KatScriptError
from testutils.data import STRINGS
from testutils.tokens import IMPLICITLINEEND, ENDMARKER, STRING


@pytest.mark.parametrize("data", STRINGS)
def test_strings(tokenizer, data):
    assert list(tokenizer.tokenize(data.script)) == [
        STRING(1, 1, data.script),
        IMPLICITLINEEND(1, 1 + len(data.script)),
        ENDMARKER(2),
    ]


@pytest.mark.parametrize(
    "string",
    (
        '"my \nstring"',
        '"my \n\rstring"',
        '"my \r\nstring"',
        '"\n\nmy\r\n\r \n \r \r\nstr\n\ring\n\r"',
    ),
)
def test_strings_cannot_have_newlines(tokenizer, string):
    """Test that strings cannot contain newline characters."""
    with pytest.raises(KatScriptError, match=r"\""):
        list(tokenizer.tokenize(string))
