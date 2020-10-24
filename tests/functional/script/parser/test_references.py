"""Kat file parser reference syntax tests."""

import pytest
from finesse.script import KatParserError, KatReferenceError


@pytest.fixture
def model_with_references():
    import finesse

    kat = finesse.Model()
    kat.parse(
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
        l l2 P=&l1.P
        """
    )


def test_default_reference(parser):
    """Test that references to elements (and not their model parameters) return their default."""
    model = parser.parse(
        """
        var myvar 180
        l l1
        l l2 P=&l1.P phase=&myvar
        """
    )

    assert model.l2.phase.eval() == 180


def test_reference_to_element_without_default_parameter_invalid(parser):
    """Test that references to elements without default model parameters is invalid."""
    with pytest.raises(
        KatParserError,
        match=r"l1 cannot be referenced because Laser has no default model parameter",
    ):
        parser.parse(
            """
            l l1
            l l2 P=&l1.P phase=&l1
            """
        )


def test_non_existent_reference_parameter_invalid(parser):
    """Test a component parameter that references a non-existent component is invalid."""
    with pytest.raises(KatReferenceError, match=r"'l2' does not exist in the model"):
        parser.parse("l l1 P=&l2.P")


def test_parameter_reference_to_self_invalid(parser):
    """Test that a component parameter that references itself is invalid."""
    with pytest.raises(
        KatParserError,
        match=(
            r"There are statements containing references to each other, which are not allowed"
        ),
    ):
        parser.parse("l l1 P=&l1.P")


def test_cyclic_parameter_references_on_one_element_invalid(parser):
    """Test that parameter A.x that references A.y where A.y references A.x is invalid."""
    with pytest.raises(
        KatParserError,
        match=(
            r"There are statements containing references to each other, which are not allowed"
        ),
    ):
        parser.parse("mirror m1 R=1-&m1.T T=1-&m1.R")


def test_cyclic_parameter_references_between_two_elements_invalid(parser):
    """Test that parameter A.x that references B.x where B.x references A.x is invalid."""
    with pytest.raises(
        KatParserError,
        match=(
            r"There are statements containing references to each other, which are not allowed"
        ),
    ):
        parser.parse(
            """
            mirror m1 R=&m2.R T=&m2.T
            mirror m2 R=&m1.R T=&m1.T
            """
        )


def test_references(model_with_references):
    assert model_with_references.ITM.R.eval() == 1 - model_with_references.ETM.T.eval()
    assert model_with_references.spaces.sCAV.L.eval() == 1


def test_first_run(model_with_references):
    model_with_references.run()


def test_second_parse_run(model_with_references_second_parse):
    model_with_references_second_parse.run()


def test_geometric_parameters_as_references(parser):
    """Test a model containing a geometric model parameter referencing another element's value.

    See #172.
    """
    model = parser.parse(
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
