from hypothesis import given
from finesse.script import parse
from ......util import kat_script_line


@given(line=kat_script_line())
def test_kat_script_line_fuzzing(line):
    parse(line)
