from finesse import Model
from finesse.components import Beamsplitter, Cavity, Laser, Mirror
from finesse.components.node import NodeType
from finesse.gaussian import BeamParam

ifo = Model()
ifo.add(
    [
        Laser('lsr'),
        Beamsplitter('bsp'),
        Mirror('itmx', Rc=-2.5),
        Mirror('etmx', Rc=2.5),
        Mirror('itmy', Rc=-2.5),
        Mirror('etmy', Rc=2.5)
    ]
)
ifo.connect(ifo.lsr, 1, ifo.bsp, 1, L=0.5)
ifo.connect(ifo.bsp, 3, ifo.itmx, 1, L=0.5)
ifo.connect(ifo.itmx, 2, ifo.etmx, 1, L=1.0)
ifo.connect(ifo.bsp, 2, ifo.itmy, 1, L=0.5)
ifo.connect(ifo.itmy, 2, ifo.etmy, 1, L=1.0)

ifo.add(Cavity('fpcx', ifo.itmx.nodes.n2o, ifo.itmx.nodes.n2i))
ifo.add(Cavity('fpcy', ifo.itmy.nodes.n2o, ifo.itmy.nodes.n2i))

ifo.lsr.nodes.n1o.q = BeamParam(q=(-1.2 + 1.4j))
ifo.beam_trace()

for node in ifo.network:
    if node.type == NodeType.OPTICAL:
        print("{}.q = {}".format(node, node.q))
