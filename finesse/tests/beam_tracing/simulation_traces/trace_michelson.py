from finesse import Model
from finesse.components import Beamsplitter, Laser, Mirror
from finesse.gaussian import BeamParam

from pykat import finesse
from pykat.tools.detecting import all_bp_detectors

import tracetestutils as ttu

ifo = Model()
ifo.add(
    [Laser("L0"), Beamsplitter("BS"), Mirror("MX", Rc=2.5), Mirror("MY", Rc=2.5)]
)
ifo.connect(ifo.L0.n1, ifo.BS.n1, L=0.5)
ifo.connect(ifo.BS.n3, ifo.MX.n1, L=1.0)
ifo.connect(ifo.BS.n2, ifo.MY.n1, L=1.0)

ifo.L0.n1.o.q = BeamParam(q=(-1.2 + 1.4j))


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

ttu.compare_tracing_results(ifo, base)
