import pytest
from finesse.components.laser import Laser


@pytest.fixture
def laser_model(model):
    model.add(Laser("l1"))
    return model


@pytest.mark.parametrize(
    "kwargs,argument_defaults,prefer_keywords,expected",
    (
        ## No TEM commands.
        (None, False, False, ""),
        (None, False, True, ""),
        (None, True, False, ""),
        (None, True, True, ""),
        ## Non-empty commands.
        # No phase.
        ({"n": 0, "m": 0, "factor": 0}, False, False, "tem(l1, 0, 0, 0)"),
        (
            {"n": 0, "m": 0, "factor": 0},
            False,
            True,
            "tem(laser=l1, n=0, m=0, factor=0)",
        ),
        ({"n": 0, "m": 0, "factor": 0}, True, False, "tem(l1, 0, 0, 0, 0.0)"),
        (
            {"n": 0, "m": 0, "factor": 0},
            True,
            True,
            "tem(laser=l1, n=0, m=0, factor=0, phase=0.0)",
        ),
        # Phase set to default.
        ({"n": 0, "m": 0, "factor": 0, "phase": 0.0}, False, False, "tem(l1, 0, 0, 0)"),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 0.0},
            False,
            True,
            "tem(laser=l1, n=0, m=0, factor=0)",
        ),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 0.0},
            True,
            False,
            "tem(l1, 0, 0, 0, 0.0)",
        ),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 0.0},
            True,
            True,
            "tem(laser=l1, n=0, m=0, factor=0, phase=0.0)",
        ),
        # Phase not set to default.
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 45},
            False,
            False,
            "tem(l1, 0, 0, 0, 45)",
        ),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 45},
            False,
            True,
            "tem(laser=l1, n=0, m=0, factor=0, phase=45)",
        ),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 45},
            True,
            False,
            "tem(l1, 0, 0, 0, 45)",
        ),
        (
            {"n": 0, "m": 0, "factor": 0, "phase": 45},
            True,
            True,
            "tem(laser=l1, n=0, m=0, factor=0, phase=45)",
        ),
    ),
)
def test_tem(
    model, unparse_command, kwargs, argument_defaults, prefer_keywords, expected
):
    model.add(Laser("l1"))

    if kwargs:
        model.l1.tem(**kwargs)

    script = unparse_command(
        model,
        "tem",
        multi=True,
        argument_defaults=argument_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected
