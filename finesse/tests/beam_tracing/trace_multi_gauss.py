from finesse import Model
from finesse.components import Beamsplitter, Cavity, Laser, Mirror
from finesse.gaussian import BeamParam

from pykat import finesse

def all_bp_probes(base, param='q', direction='x'):
    code = ""
    for node in base.nodes.getNodes().keys():
        code += "bp bp{n} {d} {p} {n}\n".format(
            n=node, d=direction, p=param
        )
    return code

ifo = Model()
ifo.add(
    [
        Laser('L0'),
        Laser('L1'),
        Beamsplitter('BS'),
        Mirror('ITM', Rc=-2.5),
        Mirror('ETM', Rc=2.5)
    ]
)
ifo.connect(ifo.L0.n1, ifo.BS.n1, L=0.5)
ifo.connect(ifo.L1.n1, ifo.BS.n4, L=0.5)
ifo.connect(ifo.BS.n3, ifo.ITM.n1, L=1.0)
ifo.connect(ifo.ITM.n2, ifo.ETM.n1, L=1.0)

ifo.add(Cavity("cav", ifo.ITM.n2.o, ifo.ITM.n2.i))

ifo.L0.n1.o.q = BeamParam(q=(-2.0 + 1.4j))
ifo.L1.n1.o.q = BeamParam(q=(-2.1 + 1.3j))
ifo.beam_trace()

print("Finesse 3 trace results:")
print("------------------------")

for node in ifo.optical_nodes:
    print("{}.q = {}".format(node, node.q))

base = finesse.kat()
base.verbose = False
base.parse("""
maxtem 2

l L0 1 0 nL0
s s1 0.5 nL0 nBS1

l L1 1 0 nL1
s s2 0.5 nL1 nBS4

bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nBS4

s sx 1.0 nBS3 nITM1

m ITM 0.5 0.5 0 nITM1 nITM2
s sc 1.0 nITM2 nETM1
m ETM 0.5 0.5 0 nETM1 nETM2

attr ITM Rc -2.5
attr ETM Rc 2.5

cav cavX ITM nITM2 ETM nETM1

gauss* g1 L0 nL0 -2.0 1.4
gauss* g2 L1 nL1 -2.1 1.3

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
