from finesse import Model
from finesse.components import Laser, Mirror

def fabry_perot():
    model = Model()
    model.chain(
        Laser('lsr'), 1.0,
        Mirror('itm'),
        2.0,
        Mirror('etm')
    )
    print(
        model.full_path(
            model.lsr.nodes.n1o,
            model.etm.nodes.n2o,
            via_node=model.itm.nodes.n2i
        )
    )

fabry_perot()
