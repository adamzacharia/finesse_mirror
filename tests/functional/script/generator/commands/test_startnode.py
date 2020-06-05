"""Kat script startnode command generator unit tests."""

import pytest
from finesse import Model
from finesse.components import Laser
from finesse.script.spec import TemplateSpec


@pytest.fixture
def startnode_model():
    model = Model()
    model.add(Laser("l1"))
    return model


def test_startnode_canonical(generator, startnode_model):
    """Test dumped canonical kat script for startnode command."""
    # No start node by default.
    assert generator.command_script(startnode_model, "model", "startnode") is None

    startnode_model.startnode = None
    assert generator.command_script(startnode_model, "model", "startnode") is None

    startnode_model.startnode = startnode_model.l1.p1.o
    assert (
        generator.command_script(startnode_model, "model", "startnode")
        == "model startnode l1.p1.o"
    )


def test_startnode_canonical__keyword_arg_mode(generator, startnode_model):
    """Test dumped canonical kat script for startnode command, in keyword argument mode."""
    # No start node by default.
    assert (
        generator.command_script(
            startnode_model, "model", "startnode", template_flags=TemplateSpec.KWARGS
        )
        is None
    )

    startnode_model.startnode = None
    assert (
        generator.command_script(
            startnode_model, "model", "startnode", template_flags=TemplateSpec.KWARGS
        )
        is None
    )

    startnode_model.startnode = startnode_model.l1.p1.o
    assert (
        generator.command_script(
            startnode_model, "model", "startnode", template_flags=TemplateSpec.KWARGS
        )
        == "model startnode node=l1.p1.o"
    )
