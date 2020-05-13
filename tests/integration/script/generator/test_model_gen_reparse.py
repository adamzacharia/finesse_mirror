"""Test that generated kat script for models parses back into equivalent models."""

from finesse.components import (
    Beamsplitter,
    Cavity,
    Isolator,
    Laser,
    Lens,
    Mirror,
    Modulator,
)
from finesse.detectors import PowerDetector
from finesse.analysis.actions import Xaxis
from ....util import assert_generate_reparse_equivalent


def test_model_gen_reparse(parser, generator, model):
    """Test that kat script generated from a model parses into the same model."""
    model.chain(
        Laser("l1", P=10, phase=180),
        Isolator("isol1", S=60.0),
        Modulator("mod1", f=10e6, midx=0.1, order=3),
        Lens("lens1", f=10.5),
        Beamsplitter("bs1", R=0.5, T=0.5, alpha=45),
    )

    imy = Mirror("imx", T=1e-3, L=0, phi=0)
    emy = Mirror("emx", T=10e-6, L=0, phi=0)

    model.connect(model.bs1.p2, imy.p2)
    model.connect(imy.p1, emy.p1)

    imx = Mirror("imy", T=imy.T.ref, L=imy.L.ref, phi=imy.phi.ref)
    emx = Mirror("emy", T=emy.T.ref, L=emy.L.ref, phi=-emy.phi.ref)

    model.connect(model.bs1.p3, imx.p2)
    model.connect(imx.p1, emx.p1)

    model.add(Cavity("cavy", source=model.imy.p1.o))
    model.add(Cavity("cavx", source=model.imx.p1.o))
    model.add(PowerDetector("pdout", node=model.bs1.p4.o))

    model.analysis = Xaxis(model.emx.phi, "lin", 0, 90, 1001)

    assert_generate_reparse_equivalent(parser, generator, model)
