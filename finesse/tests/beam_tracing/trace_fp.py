from finesse import Model, BeamParam
from finesse.components import Cavity, Laser, Mirror
from finesse.components.node import NodeType

model = Model()
model.chain(
    Laser('lsr'), 0.5,
    Mirror('itm', Rc=-2.5),
    1.0,
    Mirror('etm', Rc=2.5)
)
model.add(Cavity('fpc', model.itm.nodes.n2o, model.itm.nodes.n2i))

model.lsr.nodes.n1o.q = BeamParam(q=(-1.0 + 0.8j))
model.beam_trace()

for node in model.network:
    if node.type == NodeType.OPTICAL:
        print("{}.q = {}".format(node, node.q))
