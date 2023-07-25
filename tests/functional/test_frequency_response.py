# %%
import numpy as np
import finesse
from finesse.analysis.actions import FrequencyResponse


def test_sqz_sideband_frequency_response_phase():
    model = finesse.script.parse(
        """
    sq SQZ 0
    bs BS L=0 T=1e-14
    laser L0 P=1/1e-14 phase=-90
    readout_dc PD
    link(SQZ, 1000, BS.p1, BS.p2, PD)
    link(L0, BS.p4)
    fsig(1)
    """
    )

    sol = model.run(
        FrequencyResponse(
            np.geomspace(0.1, 1000, 3),
            [model.SQZ.upper, model.SQZ.lower_conj],
            model.PD.DC.o,
        )
    )
    # conjugate of lower and upper have same phase propagation
    assert np.allclose(
        np.angle(sol["SQZ.upper", "PD.DC.o"]),
        np.angle(sol["SQZ.lower_conj", "PD.DC.o"]),
    )
