from finesse import Model, BeamParam
from finesse.components import Cavity, Laser, Mirror
from finesse.tracing.train import Train

model = Model()

model.chain(
    Laser('lsr'),
    0.5,
    Mirror('itm', Rc=-2.5),
    1.0,
    Mirror('etm', Rc=2.5)
)

model.add(Cavity('fpc', model.itm.n2.o, model.itm.n2.i))

model.lsr.n1.o.q = BeamParam(q=(-1.0 + 0.8j))

# required?
#model.beam_trace()

system = Train(model)
system.allow(model.itm.n1.o.attached_space.L, bounds=(0, 10))
system.target(model.etm.n1.o.q.beamsize, value=3e-3)

def print_nodes(model):
    for node in model.optical_nodes:
        print("%s.q = %s" % (node, node.q))

print("Model before solving:")
print_nodes(model)

system.solve()

print("Model after solving:")
print_nodes(model)

print("Target:")
print(model.etm.n1.o.q.beamsize())
