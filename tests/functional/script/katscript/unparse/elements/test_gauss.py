import pytest
from finesse.components import Mirror
from finesse.components.gauss import Gauss
from finesse.script import unparse
from finesse.script.spec import GaussDumper


@pytest.fixture(scope="module")
def gauss_dumper(spec):
    def _(directive, model):
        adapter = spec.elements[directive]
        gauss_dumper = GaussDumper()
        return gauss_dumper(adapter, model)

    return _


@pytest.mark.parametrize(
    "beam_params,argument_defaults,prefer_keywords,expected",
    (
        ({"w0": 10e-3, "z": -1200}, False, False, "gauss g1 m1.p1.o w0=0.01 z=-1200"),
        (
            {"w0": 10e-3, "z": -1200},
            False,
            True,
            "gauss g1 node=m1.p1.o w0=0.01 z=-1200",
        ),
        ({"w0": 10e-3, "z": -1200}, True, False, "gauss g1 m1.p1.o 0 w0=0.01 z=-1200"),
        (
            {"w0": 10e-3, "z": -1200},
            True,
            True,
            "gauss g1 node=m1.p1.o priority=0 w0=0.01 z=-1200",
        ),
        ({"z": 100, "zr": 10000}, False, False, "gauss g1 m1.p1.o z=100 zr=10000"),
        ({"z": 100, "zr": 10000}, False, True, "gauss g1 node=m1.p1.o z=100 zr=10000"),
        ({"z": 100, "zr": 10000}, True, False, "gauss g1 m1.p1.o 0 z=100 zr=10000"),
        (
            {"z": 100, "zr": 10000},
            True,
            True,
            "gauss g1 node=m1.p1.o priority=0 z=100 zr=10000",
        ),
        ({"w": 1e-3, "Rc": -1}, False, False, "gauss g1 m1.p1.o w=0.001 Rc=-1"),
        ({"w": 1e-3, "Rc": -1}, False, True, "gauss g1 node=m1.p1.o w=0.001 Rc=-1"),
        ({"w": 1e-3, "Rc": -1}, True, False, "gauss g1 m1.p1.o 0 w=0.001 Rc=-1"),
        (
            {"w": 1e-3, "Rc": -1},
            True,
            True,
            "gauss g1 node=m1.p1.o priority=0 w=0.001 Rc=-1",
        ),
        (
            {"w": 1e-3, "Rc": float("inf")},
            False,
            False,
            "gauss g1 m1.p1.o w=0.001 Rc=inf",
        ),
        (
            {"w": 1e-3, "Rc": float("inf")},
            False,
            True,
            "gauss g1 node=m1.p1.o w=0.001 Rc=inf",
        ),
        (
            {"w": 1e-3, "Rc": float("inf")},
            True,
            False,
            "gauss g1 m1.p1.o 0 w=0.001 Rc=inf",
        ),
        (
            {"w": 1e-3, "Rc": float("inf")},
            True,
            True,
            "gauss g1 node=m1.p1.o priority=0 w=0.001 Rc=inf",
        ),
    ),
)
def test_gauss(
    gauss_dumper, model, beam_params, argument_defaults, prefer_keywords, expected
):
    model.add(Mirror("m1"))
    model.add(Gauss("g1", model.m1.p1.o, **beam_params))
    dumps = gauss_dumper("gauss", model)
    element_dump = next(iter(dumps))
    script = unparse(
        element_dump,
        argument_defaults=argument_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected
