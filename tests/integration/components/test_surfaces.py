# pylint: disable=no-member

"""Integration test cases for surfaces."""

import pytest
import numpy as np
from finesse.components import Beamsplitter, Mirror


@pytest.mark.parametrize(
    "Rcx,Rcy",
    (
        (np.inf, np.inf),
        (np.inf, -np.inf),
        (-np.inf, np.inf),
        (-np.inf, -np.inf),
        (1, 1),
        (1, -1),
        (-1, 1),
        (-1, -1),
        (3.141, 6.282),
        (3.141, -6.282),
        (-3.141, 6.282),
        (-3.141, -6.282),
        (1e9, 1e-6),
        (1e9, -1e-6),
        (-1e9, 1e-6),
        (-1e9, -1e-6),
    ),
)
def test_mirror_matches_identical_beamsplitter(Rcx, Rcy):
    """Test that the ABCD matrix of a mirror matches that of an identical beamsplitter.

    The sign of Rc matters when we test against port pairs on the opposite surface. See
    https://finesse.readthedocs.io/en/latest/api/components/mirror/generated/finesse.components.mirror.Mirror.ABCD.html#finesse.components.mirror.Mirror.ABCD.

    For REFLECTION:

                  Mirror( Rcx,  Rcy).p1.i ->       Mirror( Rcx,  Rcy).p1.o

                                     is equal to:

        1.        Mirror(-Rcx, -Rcy).p2.i ->       Mirror(-Rcx, -Rcy).p2.o
        2.  Beamsplitter( Rcx,  Rcy).p1.i -> Beamsplitter( Rcx,  Rcy).p2.o
        3.  Beamsplitter( Rcx,  Rcy).p2.i -> Beamsplitter( Rcx,  Rcy).p1.o
        4.  Beamsplitter(-Rcx, -Rcy).p3.i -> Beamsplitter(-Rcx, -Rcy).p4.o
        5.  Beamsplitter(-Rcx, -Rcy).p4.i -> Beamsplitter(-Rcx, -Rcy).p3.o

    For TRANSMISSION:

                  Mirror( Rcx,  Rcy).p1.i ->       Mirror( Rcx,  Rcy).p2.o

                                     is equal to:

        1.        Mirror(-Rcx, -Rcy).p2.i ->       Mirror(-Rcx, -Rcy).p1.o
        2.  Beamsplitter( Rcx,  Rcy).p1.i -> Beamsplitter( Rcx,  Rcy).p3.o
        3.  Beamsplitter( Rcx,  Rcy).p2.i -> Beamsplitter( Rcx,  Rcy).p4.o
        4.  Beamsplitter(-Rcx, -Rcy).p3.i -> Beamsplitter(-Rcx, -Rcy).p1.o
        5.  Beamsplitter(-Rcx, -Rcy).p4.i -> Beamsplitter(-Rcx, -Rcy).p2.o
    """
    # Reference mirror.
    m_ref = Mirror("m_ref", Rc=(Rcx, Rcy))

    ## Each test below checks x- then y-directions.

    # Reflection
    r_lhs_x = m_ref.ABCD(m_ref.p1.i, m_ref.p1.o, direction="x")
    r_lhs_y = m_ref.ABCD(m_ref.p1.i, m_ref.p1.o, direction="y")

    # (1)
    m_cmp = Mirror("m_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(r_lhs_x == m_cmp.ABCD(m_cmp.p2.i, m_cmp.p2.o, direction="x"))
    assert np.all(r_lhs_y == m_cmp.ABCD(m_cmp.p2.i, m_cmp.p2.o, direction="y"))

    del m_cmp

    # (2)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(Rcx, Rcy))
    assert np.all(r_lhs_x == bs_cmp.ABCD(bs_cmp.p1.i, bs_cmp.p2.o, direction="x"))
    assert np.all(r_lhs_y == bs_cmp.ABCD(bs_cmp.p1.i, bs_cmp.p2.o, direction="y"))

    del bs_cmp

    # (3)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(Rcx, Rcy))
    assert np.all(r_lhs_x == bs_cmp.ABCD(bs_cmp.p2.i, bs_cmp.p1.o, direction="x"))
    assert np.all(r_lhs_y == bs_cmp.ABCD(bs_cmp.p2.i, bs_cmp.p1.o, direction="y"))

    del bs_cmp

    # (4)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(r_lhs_x == bs_cmp.ABCD(bs_cmp.p3.i, bs_cmp.p4.o, direction="x"))
    assert np.all(r_lhs_y == bs_cmp.ABCD(bs_cmp.p3.i, bs_cmp.p4.o, direction="y"))

    del bs_cmp

    # (5)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(r_lhs_x == bs_cmp.ABCD(bs_cmp.p4.i, bs_cmp.p3.o, direction="x"))
    assert np.all(r_lhs_y == bs_cmp.ABCD(bs_cmp.p4.i, bs_cmp.p3.o, direction="y"))

    del bs_cmp

    del r_lhs_x
    del r_lhs_y

    # Transmission
    t_lhs_x = m_ref.ABCD(m_ref.p1.i, m_ref.p2.o, direction="x")
    t_lhs_y = m_ref.ABCD(m_ref.p1.i, m_ref.p2.o, direction="y")

    # (1)
    m_cmp = Mirror("m_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(t_lhs_x == m_cmp.ABCD(m_cmp.p2.i, m_cmp.p1.o, direction="x"))
    assert np.all(t_lhs_y == m_cmp.ABCD(m_cmp.p2.i, m_cmp.p1.o, direction="y"))

    del m_cmp

    # (2)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(Rcx, Rcy))
    assert np.all(t_lhs_x == bs_cmp.ABCD(bs_cmp.p1.i, bs_cmp.p3.o, direction="x"))
    assert np.all(t_lhs_y == bs_cmp.ABCD(bs_cmp.p1.i, bs_cmp.p3.o, direction="y"))

    del bs_cmp

    # (3)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(Rcx, Rcy))
    assert np.all(t_lhs_x == bs_cmp.ABCD(bs_cmp.p2.i, bs_cmp.p4.o, direction="x"))
    assert np.all(t_lhs_y == bs_cmp.ABCD(bs_cmp.p2.i, bs_cmp.p4.o, direction="y"))

    del bs_cmp

    # (4)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(t_lhs_x == bs_cmp.ABCD(bs_cmp.p3.i, bs_cmp.p1.o, direction="x"))
    assert np.all(t_lhs_y == bs_cmp.ABCD(bs_cmp.p3.i, bs_cmp.p1.o, direction="y"))

    del bs_cmp

    # (5)
    bs_cmp = Beamsplitter("bs_cmp", Rc=(-Rcx, -Rcy))
    assert np.all(t_lhs_x == bs_cmp.ABCD(bs_cmp.p4.i, bs_cmp.p2.o, direction="x"))
    assert np.all(t_lhs_y == bs_cmp.ABCD(bs_cmp.p4.i, bs_cmp.p2.o, direction="y"))

    del bs_cmp

    del t_lhs_x
    del t_lhs_y
