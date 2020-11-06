"""Kat file parser reference syntax tests."""

import pytest
from finesse.script import KatParserError


@pytest.fixture
def model_with_references():
    import finesse

    kat = finesse.Model()
    kat.parse(
        """
        pd P ITM.p1.o

        l L0 P=1
        s s1 L0.p1 ITM.p1
        m ITM R=1-&ITM.T T=&ETM.T
        s sCAV ITM.p2 ETM.p1 L=1
        m ETM R=1-&ETM.T T=0.01 phi=&ITM.phi
        """
    )

    return kat


@pytest.fixture
def model_with_references_second_parse(model_with_references):
    model_with_references.parse("xaxis L0.P lin 0 100 10")
    return model_with_references


def test_reference(parser):
    """Test parameter reference syntax."""
    parser.parse(
        """
        l l1
        l l2 (
            P=&l1.P
        )
        """
    )


def test_default_reference(parser):
    """Test that references to elements (and not their model parameters) return their default."""
    model = parser.parse(
        """
        var myvar 180
        l l1
        l l2 (
            P=&l1.P
            phase=&myvar
        )
        """
    )

    assert model.l2.phase.eval() == 180


def test_reference_to_element_without_default_parameter_invalid(parser):
    """Test that references to elements without default model parameters is invalid."""
    with pytest.raises(
        ValueError,
        match=r"l1 cannot be referenced because Laser has no default model parameter",
    ):
        parser.parse(
            """
            l l1
            l l2 (
                P=&l1.P
                phase=&l1
            )
            """
        )


def test_non_existent_reference_parameter_invalid(parser):
    """Test a component parameter that references a non-existent component is invalid."""
    with pytest.raises(
        KatParserError, match=r"Element 'l2' does not exist in the model"
    ):
        parser.parse(
            """
            l l1 (
                P=&l2.P
            )
            """
        )


@pytest.mark.xfail(reason="fixed in !33")
def test_self_reference_parameter_invalid(parser):
    """Test a component parameter that references itself is invalid."""
    with pytest.raises(
        KatParserError, match=r"Cannot set value of l1.P to refer to itself"
    ):
        parser.parse(
            """
            l l1 (
                P=&l1.P
            )
            """
        )


def test_references(model_with_references):
    assert model_with_references.ITM.R.eval() == 1 - model_with_references.ITM.T.eval()
    assert model_with_references.ETM.phi.value == model_with_references.ITM.phi.ref


def test_first_run(model_with_references):
    model_with_references.run()


def test_second_parse_run(model_with_references_second_parse):
    model_with_references_second_parse.run()
