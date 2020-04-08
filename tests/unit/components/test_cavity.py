# pylint: disable=no-member

"""Cavity unit tests."""

import pytest
import numpy as np
from networkx.exception import NetworkXNoPath
from finesse import Model
from finesse.components import Cavity, Mirror, Beamsplitter


def mdl_triangular():
    """Triangular cavity model.

    NOTE: this isn't a @pytest.fixture because it's used multiple times in functions below.
    """
    m1 = Beamsplitter("m1", T=500e-6, L=0, Rc=12)
    m2 = Beamsplitter("m2", T=15e-6, L=0)
    m3 = Beamsplitter("m3", T=15e-6, L=0)
    model = Model()
    model.connect(m1.p1, m2.p2, L=6)
    model.connect(m2.p1, m3.p2, L=6)
    model.connect(m3.p1, m1.p2, L=6)
    return model


def cavities_equal(cav_a, cav_b):
    """Check cavity equality.

    This is implemented here and not as `Cavity.__eq__` because `Cavity` must be hashable.
    """
    if not isinstance(cav_b, cav_a.__class__):
        # Don't attempt to compare against unrelated types.
        return NotImplemented

    return (
        cav_a.round_trip_length == cav_b.round_trip_length
        and cav_a.round_trip_gouy == cav_b.round_trip_gouy
        and cav_a.FSR == cav_b.FSR
        and cav_a.power == cav_b.power
        and cav_a.loss == cav_b.loss
        and cav_a.finesse == cav_b.finesse
        and cav_a.FWHM == cav_b.FWHM
        and cav_a.pole == cav_b.pole
        and cav_a.mode_separation == cav_b.mode_separation
        and cav_a.S == cav_b.S
        and np.all(cav_a.ABCDx == cav_b.ABCDx)
        and np.all(cav_a.ABCDy == cav_b.ABCDy)  # Separate ABCDx and ABCDy comparisons
        and cav_a.q == cav_b.q  # because they're matrices.
        and cav_a.g == cav_b.g
    )


def test_choice_of_cavity_via_doesnt_matter():
    """Test that changing the via node to another node within the cavity makes no difference to \
    the computed cavity properties."""
    # Cavity without via.
    mdl_ref = mdl_triangular()
    cav_ref = Cavity("cav_ref", mdl_ref.m1.p1.o, mdl_ref.m1.p2.i)
    mdl_ref.add(cav_ref)

    # Cavities with vias.
    mdl_via1 = mdl_triangular()
    cav_via1 = Cavity(
        "cav_via1", mdl_via1.m1.p1.o, mdl_via1.m1.p2.i, via_node=mdl_via1.m2.p2.i
    )
    mdl_via1.add(cav_via1)
    mdl_via2 = mdl_triangular()
    cav_via2 = Cavity(
        "cav_via2", mdl_via2.m1.p1.o, mdl_via2.m1.p2.i, via_node=mdl_via2.m2.p1.o
    )
    mdl_via2.add(cav_via2)
    mdl_via3 = mdl_triangular()
    cav_via3 = Cavity(
        "cav_via3", mdl_via3.m1.p1.o, mdl_via3.m1.p2.i, via_node=mdl_via3.m3.p2.i
    )
    mdl_via3.add(cav_via3)
    mdl_via4 = mdl_triangular()
    cav_via4 = Cavity(
        "cav_via4", mdl_via4.m1.p1.o, mdl_via4.m1.p2.i, via_node=mdl_via4.m3.p1.o
    )
    mdl_via4.add(cav_via4)

    # Compute cavity parameters (NOTE: shouldn't be needed - see #64).
    cav_ref.update()
    cav_via1.update()
    cav_via2.update()
    cav_via3.update()
    cav_via4.update()

    assert cavities_equal(cav_ref, cav_via1)
    assert cavities_equal(cav_ref, cav_via2)
    assert cavities_equal(cav_ref, cav_via3)
    assert cavities_equal(cav_ref, cav_via4)


def test_cavity_via_not_in_path_raises_exception():
    """Test that when a via node is specified that's not in the path, an exception is raised.

    See Also
    --------
    :func:`tests.unit.models.tracing.test_paths.test_optical_path_via_node_not_in_path_raises_exception`
    """

    # The used model connects m1.p1.o -> m2.p2.i, m2.p1.o -> m3.p2.i, m3.p1.o -> m1.p2.i.
    with pytest.raises(NetworkXNoPath):
        mdl = mdl_triangular()
        cav = Cavity("cav", mdl.m1.p1.o, mdl.m1.p2.i, via_node=mdl.m1.p1.i)
        mdl.add(cav)
        cav.update()
    with pytest.raises(NetworkXNoPath):
        mdl = mdl_triangular()
        cav = Cavity("cav", mdl.m1.p1.o, mdl.m1.p2.i, via_node=mdl.m1.p3.i)
        mdl.add(cav)
        cav.update()
    with pytest.raises(NetworkXNoPath):
        mdl = mdl_triangular()
        cav = Cavity("cav", mdl.m1.p1.o, mdl.m1.p2.i, via_node=mdl.m2.p2.o)
        mdl.add(cav)
        cav.update()
    with pytest.raises(NetworkXNoPath):
        mdl = mdl_triangular()
        cav = Cavity("cav", mdl.m1.p1.o, mdl.m1.p2.i, via_node=mdl.m2.p4.o)
        mdl.add(cav)
        cav.update()
