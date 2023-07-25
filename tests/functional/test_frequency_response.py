# %%
import numpy as np
import finesse
from finesse.analysis.actions import FrequencyResponse, FrequencyResponse2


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
        sol["SQZ.upper", "PD.DC.o"],
        sol["SQZ.lower_conj", "PD.DC.o"],
    )


def test_sqz_sideband_frequency_response_2_phase():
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
        FrequencyResponse2(
            np.geomspace(0.1, 1000),
            [(model.SQZ.p1.o, model.fsig.f), (model.SQZ.p1.o, -model.fsig.f)],
            [model.PD.DC.o],
        )
    )
    upper = sol.out[:, 0, 0, 0]
    lower = sol.out[:, 0, 1, 0]
    # frequency response 2 will output the un-conjugate lower sideband
    assert np.allclose(
        upper,
        lower.conj(),
    )


# %%
