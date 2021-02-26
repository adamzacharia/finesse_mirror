"""Tests for making sure that order in katscript doesn't matter."""


def test_space_instruction_order_doesnt_matter(builder):
    """Test that the order in which a space is defined in kat script does not matter."""
    # Shouldn't throw an error.
    builder.build(
        """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        s CAV ITM.p2 ETM.p1 L=1  # Defined before the ITM and ETM components.

        m ITM R=0.99 T=0.01 Rc=-10
        m ETM R=0.99 T=0.01 Rc=10

        modes(even, 4)
        """
    )
