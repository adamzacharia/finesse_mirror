"""Test cases for model component network generation."""

import pytest
from finesse import Model
from finesse.components import Laser, Beamsplitter, Mirror, Cavity
from finesse.detectors import PowerDetector


@pytest.fixture(scope="module")
def network_model():
    """Fixture with a reasonably complicated model to test component network generation."""
    model = Model()

    model.add(
        [
            Laser("L0"),
            Beamsplitter("BS"),
            Mirror("IMX"),
            Mirror("IMY"),
            Mirror("EMX"),
            Mirror("EMY"),
        ]
    )
    model.connect(model.L0.p1, model.BS.p1)
    model.connect(model.BS.p2, model.IMY.p1)
    model.connect(model.IMY.p2, model.EMY.p1)
    model.connect(model.BS.p3, model.IMX.p1)
    model.connect(model.IMX.p2, model.EMX.p1)

    model.add(PowerDetector("refl", model.IMX.p1.o))
    model.add(Cavity("cav_x", model.IMX.p2.o, model.IMX.p2.i))
    model.add(Cavity("cav_y", model.IMY.p2.o, model.IMY.p2.i))

    return model, model.to_component_network()


def test_component_network_nodes_represent_model_components(network_model):
    """Test that the nodes of component networks are the model component names."""
    model, network = network_model
    assert list(network.nodes) == [component.name for component in model.components]


def test_component_network_edges_link_model_components(network_model):
    """Test that the edges of component networks link components in the network."""
    model, network = network_model

    component_names = [component.name for component in model.components]

    for u, v in network.edges:
        assert u in component_names
        assert v in component_names


def test_component_network_edges_contain_connector_data(network_model):
    """Test that the edges of component networks contain related connector object data."""
    model, network = network_model

    for _, _, data in network.edges(data=True):
        assert "connection" in data
        # Resolve weakref and check the object is in the model's elements.
        assert data["connection"]() in model.elements.values()
