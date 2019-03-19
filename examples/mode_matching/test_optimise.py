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

system = Train(model)
system.allow(model.itm.n2.o.attached_space, 'L', bounds=(0, 10))
system.target(model.etm.n1.o.q.beamsize, value=5e-4, tol=1e-6)

result = system.solve()

print("Model after solving:")
print(model.last_trace)

print("Results:")
print(f"Beam size at ETM n1.o = {model.etm.n1.o.q.beamsize()} m")
print(f"Length of cavity = {result} m")
