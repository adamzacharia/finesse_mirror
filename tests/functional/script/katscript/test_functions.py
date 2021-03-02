import re
import pytest
from finesse.script.exceptions import KatScriptError
from ..util import dedent_multiline


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            dedent_multiline(
                """
                modes(maxtem=1)
                modes(maxtem=2)
                modes(maxtem=3)
                """
            ),
            (
                "\nlines 1-3: there can only be one 'modes' directive\n"
                "-->1: modes(maxtem=1)\n"
                "      ^^^^^\n"
                "-->2: modes(maxtem=2)\n"
                "      ^^^^^\n"
                "-->3: modes(maxtem=3)\n"
                "      ^^^^^"
            ),
            id="modes",
        ),
    ),
)
def test_duplicate_singular_functions_invalid(compiler, script, error):
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(script)


@pytest.mark.parametrize(
    "script",
    (
        pytest.param(
            dedent_multiline(
                """
                l l1
                m m1
                m m2
                link(l1, m1)
                link(m1, m2)
                """
            )
        ),
        pytest.param(
            dedent_multiline(
                """
                l l1
                signaldiode pd1
                butter F 4 lowpass 100
                amplifier G 1
                amplifier K 2
                amplifier L 3

                link(l1, pd1, F, G, l1.amp)
                link(G.p2, K, F.p1)
                link(G.p2, l1.frq)
                link(K.p2, L, l1.frq)
                """
            ),
            marks=pytest.mark.xfail(
                reason="Model.link() has a bug, making it depend on parsing order - see #199"
            ),
        ),
    ),
)
def test_duplicate_nonsingular_functions_valid(compiler, script):
    """Test that non-singular instructions can be specified multiple times."""
    compiler.compile(script)
