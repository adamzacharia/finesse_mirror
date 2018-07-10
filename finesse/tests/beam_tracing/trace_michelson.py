from finesse import Model
from finesse.components import Beamsplitter, Laser, Mirror
from finesse.components.node import NodeType
from finesse.gaussian import BeamParam

ifo = Model()
ifo.add(
    [Laser('lsr'), Beamsplitter('bsp'), Mirror('mx', Rc=2.5), Mirror('my', Rc=2.5)]
)
ifo.connect(ifo.lsr, 1, ifo.bsp, 1, L=0.5)
ifo.connect(ifo.bsp, 3, ifo.mx, 1, L=1.0)
ifo.connect(ifo.bsp, 2, ifo.my, 1, L=1.0)

ifo.lsr.nodes.n1o.q = BeamParam(q=(-1.2 + 1.4j))
ifo.beam_trace()

for node in ifo.network:
    if node.type == NodeType.OPTICAL:
        print("{}.q = {}".format(node, node.q))
