"""Kat file parser reference syntax tests."""

import re
import pytest
from finesse.script.exceptions import KatScriptError
from ..util import dedent_multiline


@pytest.fixture
def model_with_references(model):
    model.parse(
        """
        var L 1
        pd P ITM.p1.o

        l L0 P=1
        s s1 L0.p1 ITM.p1
        m ITM R=1-&ETM.T L=0
        s sCAV ITM.p2 ETM.p1 L=&L
        m ETM R=0.99 T=0.01
        """
    )

    return model


@pytest.fixture
def model_with_references_second_parse(model_with_references):
    model_with_references.parse("xaxis(L0.P, lin, 0, 100, 10)")
    return model_with_references


def test_reference(compiler):
    """Test parameter reference syntax."""
    compiler.compile(
        """
        l l1
        l l2 P=&l1.P
        """
    )


def test_default_reference(compiler):
    """Test that references to elements (and not their model parameters) return their default."""
    model = compiler.compile(
        """
        var myvar 180
        l l1
        l l2 P=&l1.P phase=&myvar
        """
    )
    assert model.l2.phase.eval() == 180


@pytest.mark.parametrize(
    "script,error",
    (
        pytest.param(
            dedent_multiline(
                """
                l l1
                l l2 P=&l1.P phase=&l1
                """
            ),
            (
                "\nline 2: l1 cannot be referenced because type 'Laser' has no default model "
                "parameter (hint: try '&l1.[some parameter]')\n"
                "   1: l l1\n"
                "-->2: l l2 P=&l1.P phase=&l1\n"
                "                         ^^^"
            ),
            id="ref-to-element-without-default-parameter",
        ),
        pytest.param(
            "l l1 P=&l2.P",
            (
                "\nline 1: model has no attribute 'l2.P'\n"
                "-->1: l l1 P=&l2.P\n"
                "             ^^^^^"
            ),
            id="ref-to-non-existent-element",
        ),
        pytest.param(
            "l l1 P=&l2.P.",
            (
                "\nline 1: 'l2.P.' should not end with a '.'\n"
                "-->1: l l1 P=&l2.P.\n"
                "             ^^^^^^"
            ),
            id="ref-to-non-existent-element",
        ),
        pytest.param(
            "l l1 P=&l1.P",
            (
                "\nline 1: cannot set l1.P to self-referencing value l1.P\n"
                "-->1: l l1 P=&l1.P\n"
                "             ^^^^^"
            ),
            id="ref-to-self",
        ),
    ),
)
def test_invalid_reference(compiler, script, error):
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(script)


def test_references(model_with_references):
    assert model_with_references.ITM.R.eval() == 1 - model_with_references.ETM.T.eval()
    assert model_with_references.spaces.sCAV.L.eval() == 1


def test_first_run(model_with_references):
    model_with_references.run()


def test_second_parse_run(model_with_references_second_parse):
    model_with_references_second_parse.run()


def test_geometric_parameters_as_references(compiler):
    """Test a model containing a geometric model parameter referencing another element's value.

    See #172.
    """
    model = compiler.compile(
        """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        m ITM R=0.99 T=0.01 Rc=-10
        s CAV ITM.p2 ETM.p1 L=&L    # <-------
        m ETM R=0.99 T=0.01 Rc=10

        cav FP ITM.p2.o

        var L 1
        """
    )

    # Check reference.
    assert model.spaces.CAV.L.value == model.L.value
    # Check value.
    assert model.spaces.CAV.L.eval() == 1
