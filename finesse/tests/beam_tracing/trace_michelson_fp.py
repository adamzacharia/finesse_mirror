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
        Laser('lsr'),
        Beamsplitter('bsp'),
        Mirror('itmx', Rc=-2.5),
        Mirror('etmx', Rc=2.5),
        Mirror('itmy', Rc=-2.4),
        Mirror('etmy', Rc=2.5)
    ]
)
ifo.connect(ifo.lsr.n1, ifo.bsp.n1, L=0.5)
ifo.connect(ifo.bsp.n3, ifo.itmx.n1, L=1.0)
ifo.connect(ifo.itmx.n2, ifo.etmx.n1, L=2.0)
ifo.connect(ifo.bsp.n2, ifo.itmy.n1, L=1.0)
ifo.connect(ifo.itmy.n2, ifo.etmy.n1, L=2.0)

ifo.add(Cavity("cavXARM", ifo.itmx.n2.o, ifo.itmx.n2.i))
ifo.add(Cavity("cavYARM", ifo.itmy.n2.o, ifo.itmy.n2.i))

#ifo.lsr.n1.o.q = BeamParam(q=(-1.2 + 1.4j))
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

bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nBS4

s sy0 1.0 nBS2 nITMY1

m ITMY 0.5 0.5 0 nITMY1 nITMY2
s sy 2.0 nITMY2 nETMY1
m ETMY 0.5 0.5 0 nETMY1 nETMY2

attr ITMY Rc -2.4
attr ETMY Rc 2.5

s sx0 1.0 nBS3 nITMX1

m ITMX 0.5 0.5 0 nITMX1 nITMX2
s sx 2.0 nITMX2 nETMX1
m ETMX 0.5 0.5 0 nETMX1 nETMX2

attr ITMX Rc -2.5
attr ETMX Rc 2.5

cav cavXARM ITMX nITMX2 ETMX nETMX1
cav cavYARM ITMY nITMY2 ETMY nETMY1

#gauss* g1 L0 nL0 -1.2 1.4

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
