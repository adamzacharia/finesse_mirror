# """Tests for locking a Fabry-Perot cavity by applying feedback signal to ITM detuning when \
# scanning ETM detuning."""
#
# import pytest
# import numpy as np
# from finesse import Model
# import finesse.locks as locks
#
#
# @pytest.fixture(scope="module")
# def fabry_perot_with_analysis():
#     """Fabry-Perot model and analysis results."""
#     kat = Model()
#     kat.parse(
#         """
#     l L0 P=1
#
#     s s0 L0.p1 EOM.p1
#     mod EOM 40k 0.3 3
#     s s1 EOM.p2 ITM.p1
#
#     m ITM R=0.9 T=0.1
#     s sCAV ITM.p2 ETM.p1 L=1200
#     m ETM R=0.9 T=0.1
#
#     pd pdh ITM.p1.o [40k] [0]
#     pd circ ITM.p2.o
#
#     analysis xaxis ETM.phi lin 0 100 400
#     """
#     )
#     kat.add(locks.Lock("z", kat.pdh, kat.ITM.phi, -10, 1e-8))
#     sol = kat.run()
#     return kat, sol
#
#
# def test_feedback_signal(fabry_perot_with_analysis):
#     """Test Fabry-Perot feedback signal."""
#     _, out = fabry_perot_with_analysis
#     fb = out["z"]
#     etm_phis = out.x1
#     assert np.allclose(fb, etm_phis)
#
#
# def test_locked_on_resonance(fabry_perot_with_analysis):
#     """Test Fabry-Perot is locked on resonance."""
#     _, out = fabry_perot_with_analysis
#     circ = out["circ"]
#     initial = circ[0]  # First point at ETM.phi = 0 so on resonance by definition.
#     assert np.allclose(circ, initial)
