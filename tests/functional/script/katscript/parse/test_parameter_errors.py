"""Test parser parameter error rewriting."""

import pytest
from finesse.script.exceptions import KatScriptError
from .....util import dedent_multiline, escape_full


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            dedent_multiline(
                """
                m m1
                pd pd1 m1
                """
            ),
            "\nline 2: invalid type for 'pd' argument 'node': expected node, got Mirror\n"
            "   1: m m1\n"
            "-->2: pd pd1 m1\n"
            "             ^^\n"
            "Syntax: pd name node pdtype=none",
            id="pd-node-as-port",
        ),
        pytest.param(
            dedent_multiline(
                """
                m m1
                pd pd1 "m1.p1.o"
                """
            ),
            "\nline 2: invalid type for 'pd' argument 'node': expected node, got string\n"
            "   1: m m1\n"
            '-->2: pd pd1 "m1.p1.o"\n'
            "             ^^^^^^^^^\n"
            "Syntax: pd name node pdtype=none",
            id="pd-node-as-string",
        ),
    ),
)
def test_type_error(model, script, error):
    """Incorrect parameter types should display an error that offers allowed types."""
    with pytest.raises(KatScriptError, match=escape_full(error)):
        model.parse(script)


@pytest.mark.parametrize(
    "script,error",
    (
        # Single value.
        pytest.param(
            dedent_multiline(
                """
                m m1
                m m2
                s s1 m1.p1 m2.mech
                """
            ),
            "\nline 3: invalid value for 's' argument 'portB': must be an optical port\n"
            "   2: m m2\n"
            "-->3: s s1 m1.p1 m2.mech\n"
            "                 ^^^^^^^\n"
            "Syntax: s name portA=none portB=none L=0 nr=1.0 gouy_x=0 gouy_y=0",
            id="mirror-mech-as-optical-port",
        ),
        # Multiple values.
        pytest.param(
            "modes()",
            "\nline 1: invalid values for 'modes' arguments 'modes' and 'maxtem': cannot both be empty\n"
            "-->1: modes()\n"
            "            ^\n"
            "Syntax: modes(modes=none, maxtem=none, include=none, remove=none)",
            id="empty-modes",
        ),
        pytest.param(
            "modes(modes=none, maxtem=none)",
            "\nline 1: invalid values for 'modes' arguments 'modes' and 'maxtem': cannot both be empty\n"
            "-->1: modes(modes=none, maxtem=none)\n"
            "                  ^^^^         ^^^^\n"
            "Syntax: modes(modes=none, maxtem=none, include=none, remove=none)",
            id="modes-with-none",
        ),
        pytest.param(
            "modes(maxtem=none, modes=none)",
            "\nline 1: invalid values for 'modes' arguments 'modes' and 'maxtem': cannot both be empty\n"
            "-->1: modes(maxtem=none, modes=none)\n"
            "                   ^^^^        ^^^^\n"
            "Syntax: modes(modes=none, maxtem=none, include=none, remove=none)",
            id="modes-with-none-reversed-order",
        ),
    ),
)
def test_value_error(model, script, error):
    with pytest.raises(KatScriptError, match=escape_full(error)):
        model.parse(script)
