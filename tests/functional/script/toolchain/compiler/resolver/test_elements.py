import re
import pytest
from finesse.script.exceptions import KatScriptError
from ....util import dedent_multiline


@pytest.fixture
def compiler(compiler):
    # Register a command.
    compiler.spec.register_command(
        ("fake_command",), lambda a, b: None, {"singular": True, "callspec": {}}
    )

    # Register an element.
    compiler.spec.register_element(
        ("fake_element",), lambda a=None, b=None, c=None, d=None: None
    )

    return compiler


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            "__undefined_element__ myelement 1 a=2",
            "\nline 1: unknown element '__undefined_element__'\n"
            "-->1: __undefined_element__ myelement 1 a=2\n"
            "      ^^^^^^^^^^^^^^^^^^^^^",
            id="element",
        ),
        pytest.param(
            "__undefined_function__(1, a=2)",
            "\nline 1: unknown function '__undefined_function__'\n"
            "-->1: __undefined_function__(1, a=2)\n"
            "      ^^^^^^^^^^^^^^^^^^^^^^",
            id="function",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_command(
                    1,
                    __undefined_function__(1, a=2)
                )
                """
            ),
            "\nline 3: unknown function '__undefined_function__'\n"
            "   2:     1,\n"
            "-->3:     __undefined_function__(1, a=2)\n"
            "          ^^^^^^^^^^^^^^^^^^^^^^\n"
            "   4: )",
            id="nested function",
        ),
    ),
)
def test_unknown_directive_error(compiler, script, error):
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(script)


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            "fake_element 1",
            "\nline 1: missing '(' or element name\n"
            "-->1: fake_element 1\n"
            "                  ^",
            id="number instead of name",
        ),
        pytest.param(
            "fake_element a=1",
            "\nline 1: missing '(' or element name\n"
            "-->1: fake_element a=1\n"
            "                  ^",
            id="kwarg instead of name",
        ),
    ),
)
def test_element_without_name_error(compiler, script, error):
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(script)


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            dedent_multiline(
                """
                fake_element myelement
                fake_element myelement
                """
            ),
            (
                "\nlines 1-2: multiple elements with name 'myelement'\n"
                "-->1: fake_element myelement\n"
                "                   ^^^^^^^^^\n"
                "-->2: fake_element myelement\n"
                "                   ^^^^^^^^^"
            ),
            id="two elements with same name",
        ),
    ),
)
def test_duplicate_name_error(compiler, script, error):
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(script)
