"""Tests for making sure that order in katscript doesn't matter."""


def test_space_instruction_order_doesnt_matter(compiler):
    """Test that the order in which a space is defined in kat script does not matter."""
    # Shouldn't throw an error.
    compiler.compile(
        """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        s CAV ITM.p2 ETM.p1 L=1  # Defined before the ITM and ETM components.

        m ITM R=0.99 T=0.01 Rc=-10
        m ETM R=0.99 T=0.01 Rc=10

        modes(even, 4)
        """
    )


def test_cavity_property_detector(compiler):
    """Cavity property detector should parse after cavity.

    The cavity property detector takes a cavity as a parameter, but cavities are `build_last`
    components so get built after everything that isn't. Cavity property detectors therefore have
    to be built after cavities.
    """
    # Shouldn't throw an error.
    compiler.compile(
        """
        l L0 P=1
        s s0 L0.p1 ITM.p1

        m ITM Rc=-2
        s sc ITM.p2 ETM.p1 L=1
        m ETM Rc=2

        cav FP ITM.p2
        cp gx FP g x

        modes(maxtem=2)

        xaxis(ITM.phi, lin, 0, 180, 100)
        """
    )
