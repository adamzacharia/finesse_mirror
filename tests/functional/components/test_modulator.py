import numpy as np

import finesse.components as fc
import finesse.analysis.actions as fa


def test_modulator_positive_only(model):
    """Test that the positive only option generates only the positive sidebands
    """
    model.add(fc.Laser("Laser", P=1))
    model.add(fc.Modulator("Mod", 9e6, 0.2, order=2))
    model.connect(model.Laser.p1, model.Mod.p1)
    sol1 = model.run(fa.DCFields())
    model.Mod.positive_only = True
    sol2 = model.run(fa.DCFields())
    node = model.Mod.p2.o
    pos = sol1[node].squeeze()
    pos[sol1.frequencies < 0] = 0
    pos[0] = 1 - 0.5 * (1 - pos[0])
    np.testing.assert_allclose(pos, sol2[node].squeeze())
