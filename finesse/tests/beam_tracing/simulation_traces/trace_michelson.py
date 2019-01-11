from finesse import Model
from finesse.components import Beamsplitter, Laser, Mirror
from finesse.gaussian import BeamParam

from pykat import finesse
from pykat.tools.detecting import all_bp_detectors

ifo = Model()
ifo.add(
    [Laser('lsr'), Beamsplitter('bsp'), Mirror('mx', Rc=2.5), Mirror('my', Rc=2.5)]
)
ifo.connect(ifo.lsr.n1, ifo.bsp.n1, L=0.5)
ifo.connect(ifo.bsp.n3, ifo.mx.n1, L=1.0)
ifo.connect(ifo.bsp.n2, ifo.my.n1, L=1.0)

ifo.lsr.n1.o.q = BeamParam(q=(-1.2 + 1.4j))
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

s sy0 1.0 nBS2 nMY1

m MY 0.5 0.5 0 nMY1 nMY2

attr MY Rc 2.5

s sx0 1.0 nBS3 nMX1

m MX 0.5 0.5 0 nMX1 nMX2

attr MX Rc 2.5

gauss* g1 L0 nL0 -1.2 1.4

trace 8
noxaxis
yaxis re:im
""")
base.parse(all_bp_detectors(base))
out = base.run()

print("\nFinesse 2 trace results:")
print("--------------------------")
for probe in base.detectors.keys():
    print(probe + " q = {}".format(out[probe]))

#base = finesse.kat()
#base.parse("""
#maxtem 2
#
#l L0 1 0 nL0
#s s1 0.5 nL0 nBS1
#
#bs1 BS 0.5 0.5 0 45 nBS1 nBS2 nBS3 nBS4
#s BSsub1 0.0687 1.45 nBS3 nBSi2
#s BSsub2 0.0687 1.45 nBS4 nBSi4
#bs2 BSAR1 50u 0 0 -29.195 nBSi2 dump14 nXBS nPOX
#bs2 BSAR2 50u 0 0 29.195 nBSi4 dump15 nSRBS dump16
#
#s sy0 1.0 nBS2 nMY1
#
#m MY 0.5 0.5 0 nMY1 nMY2
#
#attr MY Rc 2.5
#
#s sx0 1.0 nXBS nMX1
#
#m MX 0.5 0.5 0 nMX1 nMX2
#
#attr MX Rc 2.5
#
#trace 8
#noxaxis
#pd trns nMY2
#
#debug 256
#""")
#print(base.run().stdout)
