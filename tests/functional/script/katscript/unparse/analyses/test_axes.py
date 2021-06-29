import pytest
from finesse.components import Mirror
from finesse.analysis.actions import Xaxis
from finesse.script import unparse


@pytest.fixture
def sweep_model(model):
    model.add(Mirror("m1"))
    return model


@pytest.mark.parametrize(
    "directive_defaults,argument_defaults,prefer_keywords,expected",
    (
        (False, False, False, ""),
        (False, False, True, ""),
        (False, True, False, ""),
        (False, True, True, ""),
        (True, False, False, "noxaxis()"),
        (True, False, True, "noxaxis()"),
        (True, True, False, "noxaxis(none, none, 'noxaxis')"),
        (True, True, True, "noxaxis(pre_step=none, post_step=none, name='noxaxis')"),
    ),
)
def test_noxaxis(
    spec, sweep_model, directive_defaults, argument_defaults, prefer_keywords, expected
):
    assert sweep_model.analysis is None
    adapter = spec.analyses["noxaxis"]
    dump = next(iter(adapter.getter(adapter, sweep_model)))
    script = unparse(
        dump,
        directive_defaults=directive_defaults,
        argument_defaults=argument_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected


@pytest.mark.parametrize(
    "parameter,mode,start,stop,steps,kwargs,argument_defaults,prefer_keywords,expected",
    (
        # linear, 100 steps from 0 to 1
        ("m1.R", "lin", 0, 1, 100, {}, False, False, "xaxis(m1.R, lin, 0, 1, 100)"),
        (
            "m1.R",
            "lin",
            0,
            1,
            100,
            {},
            False,
            True,
            "xaxis(parameter=m1.R, mode=lin, start=0, stop=1, steps=100)",
        ),
        (
            "m1.R",
            "lin",
            0,
            1,
            100,
            {},
            True,
            False,
            "xaxis(m1.R, lin, 0, 1, 100, false, none, none, 'xaxis')",
        ),
        (
            "m1.R",
            "lin",
            0,
            1,
            100,
            {},
            True,
            True,
            "xaxis(parameter=m1.R, mode=lin, start=0, stop=1, steps=100, relative=false, pre_step=none, post_step=none, name='xaxis')",
        ),
    ),
)
def test_xaxis(
    spec,
    sweep_model,
    parameter,
    mode,
    start,
    stop,
    steps,
    kwargs,
    argument_defaults,
    prefer_keywords,
    expected,
):
    parameter = sweep_model.reduce_get_attr(parameter)
    adapter = spec.analyses["xaxis"]
    sweep_model.analysis = Xaxis(parameter, mode, start, stop, steps, **kwargs)
    dump = next(iter(adapter.getter(adapter, sweep_model)))
    script = unparse(
        dump, argument_defaults=argument_defaults, prefer_keywords=prefer_keywords,
    )
    assert script == expected
