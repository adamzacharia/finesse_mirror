import pytest

import finesse
from finesse.components import Connector, NodeType, Port


def test_is_connected():
    model = finesse.script.parse(
        """
                              l l1
                              m m1
                              readout_dc PD
                              link(l1, m1, PD, PD.DC, l1.amp)
                              l l2
                              """
    )

    assert model.l1.p1.is_connected
    assert model.m1.p1.is_connected
    assert model.m1.p2.is_connected
    assert not model.l2.p1.is_connected
    assert not model.l1.phs.is_connected
    assert not model.l1.frq.is_connected
    assert not model.m1.mech.is_connected
    assert model.l1.amp.is_connected
    assert model.PD.DC.is_connected


def test_attached_to():
    model = finesse.script.parse(
        """
                                l l1
                                m m1
                                readout_dc PD
                                link(l1, m1, PD, PD.DC, l1.amp)
                                l l2
                                """
    )

    assert model.l1.p1.attached_to is model.spaces.l1_p1__m1_p1
    assert model.m1.p1.attached_to is model.spaces.l1_p1__m1_p1
    assert model.m1.p2.attached_to is model.spaces.m1_p2__PD_p1
    assert len(model.l1.mech.attached_to) == 0
    assert len(model.m1.mech.attached_to) == 0
    assert model.wires.PD_DC__l1_amp in model.l1.amp.attached_to
    assert model.wires.PD_DC__l1_amp in model.PD.DC.attached_to


class MockConnector(Connector):
    p1: Port

    def __init__(self, name):
        super().__init__(name)
        self._add_port("p1", NodeType.MECHANICAL)
        self.p1._add_node("node_a", None)
        self.p1._add_node("node_b", None)
        self.enabled = True

        self._register_node_coupling(
            "A_to_B",
            self.p1.node_a,
            self.p1.node_b,
            enabled_check=lambda: self.enabled,
        )


@pytest.fixture
def mock_connector_model() -> finesse.Model:
    m = finesse.Model()
    m.add(MockConnector("mock"))
    return m


def test_disabled_edges(mock_connector_model):
    assert mock_connector_model.disabled_edges == ()
    mock_connector_model.mock.enabled = False
    assert mock_connector_model.disabled_edges == (
        ("mock.p1.node_a", "mock.p1.node_b"),
    )


def test_network_without_disabled_edges(mock_connector_model):
    assert tuple(mock_connector_model.get_network_without_disabled_edges().edges) == (
        ("mock.p1.node_a", "mock.p1.node_b"),
    )
    mock_connector_model.mock.enabled = False
    assert len(mock_connector_model.get_network_without_disabled_edges().edges) == 0


def test_nodes_coupled(mock_connector_model):
    assert mock_connector_model.nodes_coupled("mock.p1.node_a", "mock.p1.node_b")
    mock_connector_model.mock.enabled = False
    assert not mock_connector_model.nodes_coupled("mock.p1.node_a", "mock.p1.node_b")
