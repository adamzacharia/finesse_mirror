"""Demonstrate the mode matching optimiser."""

from finesse import Model, BeamParam
from finesse.components import Cavity, Laser, Mirror
from finesse.tracing.assembly import Assembly

model = Model()

model.chain(
    Laser('lsr'),
    0.5,
    Mirror('itm', Rc=-2.5),
    1.0,
    Mirror('etm', Rc=2.5)
)

model.add(Cavity('fpc', model.itm.p2.o, model.itm.p2.i))

model.lsr.p1.o.q = BeamParam(q=(-1.0 + 0.8j))

model.beam_trace()
print("Prior to solving:")
print(f"Beam size at ETM p1.o = {model.etm.p1.o.q.beamsize()} m")
print(f"Length of cavity = {model.itm.p2.o.space.L} m")
print(f"ITM RoC = {model.itm.Rc} m")
print()

system = Assembly(model)

lbounds = (0, 10)
rcbounds = (-2, 5)
beamsize = 5e-4

print(f"Attempting to achieve beam size at ETM p1.o = {beamsize} m")
print(f"Allowing cavity length to vary between {lbounds[0]} m and {lbounds[1]} m")
print(f"Allowing ITM radius of curvature to vary between {rcbounds[0]} and {rcbounds[1]} m")
print()

system.allow(model.itm.p2.o.space, 'L', bounds=lbounds)
system.allow(model.itm, "Rc", bounds=rcbounds)
system.target(model.etm.p1.o, 'q', "beamsize", value=beamsize)

result = system.solve(tol=1e-8)

print("After solving:")
print(f"Beam size at ETM p1.o = {model.etm.p1.o.q.beamsize()} m")
print(f"Length of cavity = {model.itm.p2.o.space.L} m")
print(f"ITM RoC = {model.itm.Rc} m")
