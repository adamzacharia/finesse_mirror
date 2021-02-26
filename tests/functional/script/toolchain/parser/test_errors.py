import pytest
from finesse.script.exceptions import KatScriptError


def test_illegal_character(parser):
    with pytest.raises(KatScriptError, match=r"illegal character '@'"):
        parser.parse("myelement @")
