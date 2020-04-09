# pylint: disable=no-member

"""Model path tracing tests."""


# Merge with copy unit tests. Build fixture that provides a model and its deepcopy.

import copy
from unittest import TestCase

import numpy as np

import finesse
import finesse.analysis as analysis


class CavityModelCopyTestCase(TestCase):
    """Deepcopy tests for a Fabry-Perot cavity model."""

    @classmethod
    def setUpClass(cls):
        M = finesse.Kat()
        M.parse(
            """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        m ITM R=0.99 T=0.01 Rc=-10
        s CAV ITM.p2 ETM.p1 L=1
        m ETM R=0.99 T=0.01 Rc=10

        modes even maxtem=4

        gauss gL0 L0.p1.o q=(-0.2+2.5j)
        cav FP ITM.p2.o ITM.p2.i

        pd refl ITM.p1.o
        pd circ ETM.p1.i
        pd trns ETM.p2.o
        """
        )
        cls.model = M.model
        cls.model_copy = copy.deepcopy(cls.model)

        cls.out = analysis.xaxis(cls.model.ITM.phi, -180, 180, 400)
        cls.out_copy = analysis.xaxis(cls.model_copy.ITM.phi, -180, 180, 400)

    def test_laser_copied(self):
        laser = self.model.L0

        laser_copy = getattr(self.model_copy, "L0", None)
        self.assertIsNotNone(laser_copy)

        if laser_copy is not None:
            self.assertIsInstance(laser_copy, finesse.components.Laser)
            self.assertAlmostEqual(laser.P.value, laser_copy.P.value)
            self.assertAlmostEqual(laser.phase.value, laser_copy.phase.value)
            self.assertAlmostEqual(laser.f.value, laser_copy.f.value)

    def test_spaces_copied(self):
        def _compare_params_equal(space, space_copy):
            if space_copy is not None:
                self.assertIsInstance(space, finesse.components.Space)
                self.assertAlmostEqual(space.L.value, space_copy.L.value)
                self.assertAlmostEqual(space.nr.value, space_copy.nr.value)

        s0 = self.model.elements["s0"]
        sCAV = self.model.elements["CAV"]

        s0_copy = self.model_copy.elements.get("s0", None)
        sCAV_copy = self.model_copy.elements.get("CAV", None)

        self.assertIsNotNone(s0_copy)
        self.assertIsNotNone(sCAV_copy)

        _compare_params_equal(s0, s0_copy)
        _compare_params_equal(sCAV, sCAV_copy)

    def test_mirrors_copied(self):
        def _compare_params_equal(mirror, mirror_copy):
            if mirror_copy is not None:
                self.assertIsInstance(mirror_copy, finesse.components.Mirror)
                self.assertAlmostEqual(mirror.R.value, mirror_copy.R.value)
                self.assertAlmostEqual(mirror.T.value, mirror_copy.T.value)
                self.assertAlmostEqual(mirror.L.value, mirror_copy.L.value)
                self.assertAlmostEqual(mirror.phi.value, mirror_copy.phi.value)
                self.assertAlmostEqual(mirror.Rc.value, mirror_copy.Rc.value)
                self.assertAlmostEqual(mirror.xbeta.value, mirror_copy.xbeta.value)
                self.assertAlmostEqual(mirror.ybeta.value, mirror_copy.ybeta.value)

        ITM = self.model.ITM
        ETM = self.model.ETM

        ITM_copy = getattr(self.model_copy, "ITM", None)
        ETM_copy = getattr(self.model_copy, "ETM", None)

        self.assertIsNotNone(ITM_copy)
        self.assertIsNotNone(ETM_copy)

        _compare_params_equal(ITM, ITM_copy)
        _compare_params_equal(ETM, ETM_copy)

    def test_gauss_copied(self):
        gauss = self.model.gauss_commands
        gauss_copy = self.model_copy.gauss_commands

        self.assertEqual(len(gauss), len(gauss_copy))

        gauss_L0 = gauss.get(self.model.L0.p1.o)
        gauss_L0_copy = gauss_copy.get(self.model_copy.L0.p1.o)

        self.assertIsNotNone(gauss_L0_copy)

        if gauss_L0_copy is not None:
            self.assertAlmostEqual(gauss_L0.qx.w, gauss_L0_copy.qx.w)
            self.assertAlmostEqual(gauss_L0.qx.z, gauss_L0_copy.qx.z)
            self.assertAlmostEqual(gauss_L0.qy.w, gauss_L0_copy.qx.w)
            self.assertAlmostEqual(gauss_L0.qy.z, gauss_L0_copy.qy.z)

    def test_cavity_copied(self):
        cavs = self.model.cavities
        cavs_copy = self.model_copy.cavities

        self.assertEqual(len(cavs), len(cavs_copy))

        cav = cavs[0]
        cav_copy = cavs_copy[0]

        self.assertIsInstance(cav_copy, finesse.components.Cavity)

        self.assertEqual(cav_copy.source, self.model_copy.ITM.p2.o)
        self.assertEqual(cav_copy.target, self.model_copy.ITM.p2.i)

        # TODO (sjr) assert cavity parameters equal

    # TODO (sjr) test detectors copied method

    def test_selected_modes_copied(self):
        self.assertEqual(self.model.maxtem, self.model_copy.maxtem)

        homs = self.model.homs
        homs_copy = self.model_copy.homs

        self.assertListEqual(homs.tolist(), homs_copy.tolist())

    def test_outputs_equal(self):
        refl = self.out["refl"]
        refl_copy = self.out_copy["refl"]

        self.assertTrue(np.allclose(refl, refl_copy))

        circ = self.out["circ"]
        circ_copy = self.out_copy["circ"]

        self.assertTrue(np.allclose(circ, circ_copy))

        trns = self.out["trns"]
        trns_copy = self.out_copy["trns"]

        self.assertTrue(np.allclose(trns, trns_copy))
