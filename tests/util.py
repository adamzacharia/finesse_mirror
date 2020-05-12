"""Test utilities. Put any misc functionality shared by multiple tests here."""

import numpy as np
import networkx as nx
from finesse.components import Cavity
from finesse.detectors.general import Detector
from finesse.gaussian import Gauss


def models_equivalent(model_a, model_b):
    """Check :class:`.Model` equality.

    This checks that the two specified models are identical in a shallow way, i.e. they have
    elements with the same properties, equivalent networks, actions, etc.

    This is implemented here and not as `Model.__eq__` because :class:`.Model` must be hashable.
    """
    if not actions_equivalent(model_a.analysis, model_b.analysis):
        return False

    # Relies on dict ordering.
    if not all(
        [
            model_elements_equivalent(el_a, el_b)
            for el_a, el_b in zip(model_a.elements.values(), model_b.elements.values())
        ]
    ):
        return False

    if not networks_equivalent(model_a.network, model_b.network):
        return False

    return True


def networks_equivalent(network_a, network_b):
    """Check that two :class:`NetworkX graphs <nx.classes.graph.Graph>` are equal."""
    return nx.is_isomorphic(network_a, network_b)


def model_elements_equivalent(comp_a, comp_b):
    """Check :class:`.ModelElement` equality.

    This is implemented here and not as `ModelElement.__eq__` because `ModelElement` must be
    hashable.
    """

    if not isinstance(comp_a, comp_b.__class__):
        return NotImplemented

    return comp_a.name == comp_a.name and all(
        repr(param_a.value) == repr(param_b.value)
        for param_a, param_b in zip(comp_a.parameters, comp_b.parameters)
    )


def cavities_equivalent(cav_a, cav_b):
    """Check cavity equality.

    This is implemented here and not as `Cavity.__eq__` because `Cavity` must be hashable.
    """
    if not isinstance(cav_b, cav_a.__class__):
        # Don't attempt to compare against unrelated types.
        return NotImplemented

    return (
        model_elements_equivalent(cav_a, cav_b)
        and isinstance(cav_a, Cavity)
        and isinstance(cav_b, Cavity)
        and cav_a.round_trip_length == cav_b.round_trip_length
        and cav_a.round_trip_gouy == cav_b.round_trip_gouy
        and cav_a.FSR == cav_b.FSR
        and cav_a.loss == cav_b.loss
        and cav_a.finesse == cav_b.finesse
        and cav_a.FWHM == cav_b.FWHM
        and cav_a.pole == cav_b.pole
        and cav_a.mode_separation == cav_b.mode_separation
        and cav_a.S == cav_b.S
        and np.all(cav_a.ABCDx == cav_b.ABCDx)
        and np.all(cav_a.ABCDy == cav_b.ABCDy)
        and cav_a.q == cav_b.q
        and cav_a.g == cav_b.g
    )


def gauss_commands_equivalent(gauss_a, gauss_b):
    """Check gauss command equality.

    This is implemented here and not as `Gauss.__eq__` because `Gauss` must be hashable.
    """
    if not isinstance(gauss_b, gauss_a.__class__):
        # Don't attempt to compare against unrelated types.
        return NotImplemented

    return (
        model_elements_equivalent(gauss_a, gauss_b)
        and isinstance(gauss_a, Gauss)
        and isinstance(gauss_b, Gauss)
        # TODO: add more gauss command comparisons.
    )


def detectors_equivalent(det_a, det_b):
    """Check detector equality.

    This is implemented here and not as `Detector.__eq__` because `Detector` must be hashable.
    """
    if not isinstance(det_b, det_a.__class__):
        # Don't attempt to compare against unrelated types.
        return NotImplemented

    return (
        model_elements_equivalent(det_a, det_b)
        and isinstance(det_b, Detector)
        and isinstance(det_b, Detector)
        # TODO: add more detector comparisons.
    )


def actions_equivalent(act_a, act_b):
    """Check action equality.

    This is implemented here and not as `Action.__eq__` because `Action` must be hashable.
    """
    # TODO: compare more things.
    # Compare trees.
    return str(act_a) == str(act_b)


def nodes_equivalent(node_a, node_b):
    """Check node equality.

    This is implemented here and not as `Node.__eq__` because `Node` must be hashable.
    """
    return node_a.name == node_b.name and model_elements_equivalent(
        node_a.component, node_b.component
    )
