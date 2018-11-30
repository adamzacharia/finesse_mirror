from finesse import Model
from finesse.components import Beamsplitter, Cavity, Laser, Mirror
from finesse.gaussian import BeamParam

ifo = Model()
ifo.add(
    [
        Laser('lsr'),
        Beamsplitter('bsp'),
        Mirror('itmx', Rc=-2.5),
        Mirror('etmx', Rc=2.5),
        Mirror('itmy', Rc=-2.4),
        Mirror('etmy', Rc=2.5)
    ]
)
ifo.connect(ifo.lsr.n1, ifo.bsp.n1, L=0.5)
ifo.connect(ifo.bsp.n3, ifo.itmx.n1, L=0.5)
ifo.connect(ifo.itmx.n2, ifo.etmx.n1, L=1.0)
ifo.connect(ifo.bsp.n2, ifo.itmy.n1, L=0.5)
ifo.connect(ifo.itmy.n2, ifo.etmy.n1, L=1.0)

ifo.add(Cavity("cavXARM", ifo.itmx.n2.o, ifo.itmx.n2.i))
ifo.add(Cavity("cavYARM", ifo.itmy.n2.o, ifo.itmy.n2.i))

ifo.lsr.n1.o.q = BeamParam(q=(-1.2 + 1.4j))
ifo.beam_trace()

for node in ifo.optical_nodes:
    print("{}.q = {}".format(node, node.q))
