"""Test utilities. Put any misc functionality shared by multiple tests here."""

import numpy as np
import networkx as nx
from finesse.components import Cavity
from finesse.detectors.general import Detector
from finesse.gaussian import Gauss


def assert_models_equivalent(model_a, model_b):
    """Check :class:`.Model` equality.

    This checks that the two specified models are identical in a shallow way, i.e. they have
    elements with the same properties, equivalent networks, actions, etc.

    This is implemented here and not as `Model.__eq__` because :class:`.Model` must be hashable.
    """
    assert_actions_equivalent(model_a.analysis, model_b.analysis)

    # Relies on dict ordering.
    for el_a, el_b in zip(model_a.elements.values(), model_b.elements.values()):
        assert_model_elements_equivalent(el_a, el_b)

    assert_networks_equivalent(model_a.network, model_b.network)


def assert_networks_equivalent(network_a, network_b):
    """Check that two :class:`NetworkX graphs <nx.classes.graph.Graph>` are equal."""
    assert nx.is_isomorphic(network_a, network_b)


def assert_model_elements_equivalent(comp_a, comp_b):
    """Check :class:`.ModelElement` equality.

    This is implemented here and not as `ModelElement.__eq__` because `ModelElement` must be
    hashable.
    """

    if not isinstance(comp_a, comp_b.__class__):
        # Don't attempt to compare against unrelated types.
        raise NotImplementedError

    assert comp_a.name == comp_a.name
    for param_a, param_b in zip(comp_a.parameters, comp_b.parameters):
        assert param_a.eval() == param_b.eval()


def assert_cavities_equivalent(cav_a, cav_b):
    """Check cavity equality.

    This is implemented here and not as `Cavity.__eq__` because `Cavity` must be hashable.
    """
    if not isinstance(cav_b, cav_a.__class__):
        # Don't attempt to compare against unrelated types.
        raise NotImplementedError

    assert_model_elements_equivalent(cav_a, cav_b)
    assert isinstance(cav_a, Cavity)
    assert isinstance(cav_b, Cavity)
    assert cav_a.round_trip_length == cav_b.round_trip_length
    assert cav_a.round_trip_gouy == cav_b.round_trip_gouy
    assert cav_a.FSR == cav_b.FSR
    assert cav_a.loss == cav_b.loss
    assert cav_a.finesse == cav_b.finesse
    assert cav_a.FWHM == cav_b.FWHM
    assert cav_a.pole == cav_b.pole
    assert cav_a.mode_separation == cav_b.mode_separation
    assert cav_a.S == cav_b.S
    assert np.all(cav_a.ABCDx == cav_b.ABCDx)
    assert np.all(cav_a.ABCDy == cav_b.ABCDy)
    assert cav_a.q == cav_b.q
    assert cav_a.g == cav_b.g


def assert_gauss_commands_equivalent(gauss_a, gauss_b):
    """Check gauss command equality.

    This is implemented here and not as `Gauss.__eq__` because `Gauss` must be hashable.
    """
    if not isinstance(gauss_b, gauss_a.__class__):
        # Don't attempt to compare against unrelated types.
        raise NotImplementedError

    assert_model_elements_equivalent(gauss_a, gauss_b)
    assert isinstance(gauss_a, Gauss)
    assert isinstance(gauss_b, Gauss)
    # TODO: add more gauss command comparisons.


def assert_detectors_equivalent(det_a, det_b):
    """Check detector equality.

    This is implemented here and not as `Detector.__eq__` because `Detector` must be hashable.
    """
    if not isinstance(det_b, det_a.__class__):
        # Don't attempt to compare against unrelated types.
        raise NotImplementedError

    assert_model_elements_equivalent(det_a, det_b)
    assert isinstance(det_b, Detector)
    assert isinstance(det_b, Detector)
    # TODO: add more detector comparisons.


def assert_actions_equivalent(act_a, act_b):
    """Check action equality.

    This is implemented here and not as `Action.__eq__` because `Action` must be hashable.
    """
    # TODO: compare more things.
    # Compare trees.
    assert str(act_a) == str(act_b)


def assert_nodes_equivalent(node_a, node_b):
    """Check node equality.

    This is implemented here and not as `Node.__eq__` because `Node` must be hashable.
    """
    assert node_a.name == node_b.name
    assert_model_elements_equivalent(node_a.component, node_b.component)
