"""Test that generated kat script for models with various components parses back into equivalent
models."""

import pytest
from finesse import Model
from finesse.components import (
    Beamsplitter,
    Cavity,
    DirectionalBeamsplitter,
    Isolator,
    Laser,
    Lens,
    PZT,
    Mirror,
    Modulator,
    Nothing,
    Photodiode,
    SignalGenerator,
)
from finesse.components.electronics import ZPKFilter
from finesse.gaussian import Gauss
from finesse.analysis.actions import Noxaxis
from ....util import assert_generate_reparse_equivalent


# Tests of components WITHOUT references to other components.


def test_beamsplitter_gen_parse(parser, generator):
    """Test that kat script generated from beam splitter parses into the same component."""
    model = Model()
    beamsplitter = Beamsplitter(
        "bs1",
        R=0.5,
        T=0.49,
        L=0.01,
        phi=90,
        alpha=45,
        Rc=1e3,
        xbeta=0.1,
        ybeta=0.2,
        mass=10,
        signal_gain=3.141e-6,
    )
    model.add(beamsplitter)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_directional_beamsplitter_gen_parse(parser, generator):
    """Test that kat script generated from directional beam splitter parses into the same \
    component."""
    model = Model()
    dbs = DirectionalBeamsplitter("dbs1")
    model.add(dbs)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


@pytest.mark.xfail(reason="ZPKFilter is not supported by the parser yet.")
def test_filter_zpk_gen_parse(parser, generator):
    """Test that kat script generated from zpk filter parses into the same component."""
    model = Model()
    zpk = ZPKFilter("zpk1", 1, [10, 100], [100, 1000])
    model.add(zpk)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_isolator_gen_parse(parser, generator):
    """Test that kat script generated from isolator parses into the same component."""
    model = Model()
    isolator = Isolator("isol1", S=60)
    model.add(isolator)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_laser_gen_parse(parser, generator):
    """Test that kat script generated from laser parses into the same component."""
    model = Model()
    laser = Laser("l1", P=10, f=10e6, phase=90)
    model.add(laser)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_lens_gen_parse(parser, generator):
    """Test that kat script generated from lens parses into the same component."""
    model = Model()
    lens = Lens("lens1", f=5.5)
    model.add(lens)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


@pytest.mark.xfail(reason="PZT is not supported by the parser yet.")
def test_pzt_gen_parse(parser, generator):
    """Test that kat script generated from PZT parses into the same component."""
    model = Model()
    pzt = PZT("pzt1")
    model.add(pzt)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_mirror_gen_parse(parser, generator):
    """Test that kat script generated from mirror parses into the same component."""
    model = Model()
    mirror = Mirror(
        "m1",
        R=0.9,
        T=0.09,
        L=0.01,
        phi=90,
        Rc=1e3,
        xbeta=0.1,
        ybeta=0.2,
        mass=10,
        signal_gain=3.141e-6,
    )
    model.add(mirror)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_modulator_gen_parse(parser, generator):
    """Test that kat script generated from modulator parses into the same component."""
    model = Model()
    modulator = Modulator(
        "mod1", f=10e6, midx=0.3, order=3, mod_type="pm", phase=90, positive_only=True
    )
    model.add(modulator)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


@pytest.mark.xfail(reason="Nothing is not supported by the parser yet.")
def test_nothing_gen_parse(parser, generator):
    """Test that kat script generated from nothing parses into the same component."""
    model = Model()
    nothing = Nothing("nthng1")
    model.add(nothing)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_photodiode_gen_parse(parser, generator):
    """Test that kat script generated from photodiode parses into the same component."""
    model = Model()
    photodiode = Photodiode("det1", qeff=0.95)
    model.add(photodiode)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


# Tests of components WITH references to other components.


def test_two_mirror_cavity_gen_parse(parser, generator):
    """Test that kat script generated from a cavity applied to a mirror parses into the same \
    components."""
    model = Model()
    m1 = Mirror("m1", R=0.99, L=0)
    m2 = Mirror("m2", R=0.98, L=0)
    model.connect(m1.p1, m2.p1)
    cav = Cavity("cav", m1.p1.o, m1.p1.i)
    model.add(cav)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_signal_generator_applied_to_mirror(parser, generator):
    """Test that kat script generated from a signal generator applied to a mirror parses into the \
    same components."""
    model = Model()
    mirror = Mirror(
        "m1",
        R=0.9,
        T=0.09,
        L=0.01,
        phi=90,
        Rc=1e3,
        xbeta=0.1,
        ybeta=0.2,
        mass=10,
        signal_gain=3.141e-6,
    )
    model.add(mirror)
    signal_generator = SignalGenerator("sig1", mirror.phase_sig.i)
    model.add(signal_generator)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)


def test_gauss_gen_parse(parser, generator):
    """Test that kat script generated from a gauss component parses into the same component."""
    model = Model()
    model.add(Laser("l1"))
    model.add(Gauss("g1", model.l1.p1.o, w0=1e-3, z=0))
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(parser, generator, model)
