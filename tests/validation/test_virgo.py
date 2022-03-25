import pytest
import finesse.virgo


def test_common_virgo_file():
    model = finesse.Model()
    model.parse(finesse.virgo.common_virgo_file)
    model.unparse()


@pytest.mark.xfail(reason="Blocked by #465")
def test_make_virgo():
    model = finesse.virgo.make_virgo()
    model.unparse()


# @pytest.mark.parametrize("thermal_state", ('warm', 'cold'))
# @pytest.mark.parametrize("use_3f_error_signals", (True, False))
# @pytest.mark.parametrize("with_apertures", (True, False))
# def test_make_virgo(thermal_state, use_3f_error_signals, with_apertures):
#     model = finesse.virgo.make_virgo(thermal_state=thermal_state, use_3f_error_signals=use_3f_error_signals, with_apertures=with_apertures)
#     model.unparse()
