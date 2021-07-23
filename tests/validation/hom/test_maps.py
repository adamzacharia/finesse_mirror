import numpy as np
import finesse
from finesse.knm.maps import Map
from finesse.utilities.maps import circular_aperture, surface_point_absorber


def test_changing_map():
    """Tests that changing maps just run, not comparing any outputs at the moment."""
    model = finesse.Model()
    model.parse(
        """
    l l1 P=1
    m m1 L=40e-6 T=0.014 Rc=-1945
    m m2 L=40e-6 T=0 Rc=2245
    link(l1, m1, 3994, m2)
    cav c m2.p1.o

    pd P m1.p2.i

    modes(maxtem=7)

    var offset 0 # point absorber position
    """
    )

    R_ap = 0.4 / 2  # test mass radius
    x = y = np.linspace(-R_ap, R_ap, 400)

    def pabs_map(_map, model):
        h = 200e-3
        w = 20e-6
        power_absorbed = 20e-3

        return surface_point_absorber(
            _map.x - float(model.offset.value), _map.y, w, h, power_absorbed
        )

    itm_map = Map(x, y, amplitude=circular_aperture(x, y, R_ap))
    etm_map = Map(x, y, amplitude=itm_map.amplitude, displacement=pabs_map)
    # changing maps aren't picked up by refill checks
    # need to force m2 to refill at the moment
    model.m2.phi.is_tunable = True
    model.m2.reflection_map = etm_map
    model.run("xaxis(offset, lin, 0, 0.08, 25, pre_step=update_maps())")
