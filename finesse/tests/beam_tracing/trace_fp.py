from finesse import Model, BeamParam
from finesse.components import Cavity, Laser, Mirror

from pykat import finesse

def all_bp_probes(base, param='q', direction='x'):
    code = ""
    for node in base.nodes.getNodes().keys():
        code += "bp bp{n} {d} {p} {n}\n".format(
            n=node, d=direction, p=param
        )
    return code

model = Model()
model.add(Laser("L0"))
model.add(Mirror("ITM", Rc=-2.5))
model.add(Mirror("ETM", Rc=2.5))
model.connect(model.L0.n1, model.ITM.n1, L=0.5)
model.connect(model.ITM.n2, model.ETM.n1, L=1.0)

model.add(Cavity("CAV", model.ITM.n2.o, model.ITM.n2.i))

model.L0.n1.o.q = BeamParam(q=(-0.7 + 0.8j))
model.beam_trace()

print("Finesse 3 trace results:")
print("------------------------")

for node in model.optical_nodes:
    print("{}.q = {}".format(node, node.q))

base = finesse.kat()
base.verbose = False
base.parse("""
maxtem 2

l L0 1 0 nL0
s s1 0.5 nL0 nITM1

m ITM 0.5 0.5 0 nITM1 nITM2
s sc 1 nITM2 nETM1
m ETM 0.5 0.5 0 nETM1 nETM2

attr ITM Rc -2.5
attr ETM Rc 2.5

gauss* g1 L0 nL0 -0.7 0.8

cav CAV ITM nITM2 ETM nETM1

trace 8
noxaxis
yaxis re:im
""")
base.parse(all_bp_probes(base))
out = base.run()

print("\nFinesse 2 trace results:")
print("--------------------------")

for probe in base.detectors.keys():
    print(probe + " q = {}".format(out[probe]))
