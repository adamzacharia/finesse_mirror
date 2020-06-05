"""Test that generated kat script for models parses back into equivalent models."""

from finesse.components import (
    Beamsplitter,
    Cavity,
    Isolator,
    Laser,
    Lens,
    Mirror,
    Modulator,
    SignalGenerator,
)
from finesse.detectors import PowerDetector, PowerDetectorDemod1
from finesse.analysis.actions import Xaxis
from ....util import assert_generate_reparse_equivalent


def test_model_gen_reparse_1(parser, generator, model):
    """Test that kat script generated from a model parses into the same model."""
    model.chain(
        Laser("l1", P=10, phase=180),
        Isolator("isol1", S=60.0),
        Modulator("mod1", f=10e6, midx=0.1, order=3),
        Lens("lens1", f=10.5),
        Beamsplitter("bs1", R=0.5, T=0.5, alpha=45),
    )

    imy = Mirror("imy", T=1e-3, L=0, phi=0)
    emy = Mirror("emy", T=10e-6, L=0, phi=0)

    model.connect(model.bs1.p2, imy.p2)
    model.connect(imy.p1, emy.p1)

    imx = Mirror("imx", T=imy.T.ref, L=imy.L.ref, phi=imy.phi.ref)
    emx = Mirror("emx", T=emy.T.ref, L=emy.L.ref, phi=-emy.phi.ref)

    model.connect(model.bs1.p3, imx.p2)
    model.connect(imx.p1, emx.p1)

    model.add(Cavity("cavy", source=model.imy.p1.o))
    model.add(Cavity("cavx", source=model.imx.p1.o))
    model.add(PowerDetector("pdout", node=model.bs1.p4.o))

    model.analysis = Xaxis(model.emx.phi, "lin", 0, 90, 1001)

    assert_generate_reparse_equivalent(parser, generator, model)


def test_model_gen_reparse_2(parser, generator, model):
    """Test that kat script generated from a model parses into the same model."""
    model.chain(
        Laser("L0", P=1),
        Mirror("ITM", R=0.99, T=0.01),
        1,
        Mirror("ETM", R=1, T=0, phi=1),
    )

    model.add(PowerDetectorDemod1("REFL_I", node=model.ITM.p1.o, f=model.fsig.f.ref))
    model.add(SignalGenerator("sg", node=model.ETM.mech.z, amplitude=1, phase=0))

    model.fsig.f = 1
    model.analysis = Xaxis(model.fsig.f, "log", 1, 100e6, 1001)

    assert_generate_reparse_equivalent(parser, generator, model)
