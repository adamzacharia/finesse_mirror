from finesse import Model
from finesse.components import Beamsplitter, Cavity, Laser, Mirror
from finesse.gaussian import BeamParam

from pykat import finesse
from pykat.tools.detecting import all_bp_detectors

import tracetestutils as ttu

ifo = Model()
ifo.add(
    [
        Laser("L0"),
        Beamsplitter("BS"),
        Mirror("ITMX", Rc=-2.5),
        Mirror("ETMX", Rc=2.5),
        Mirror("ITMY", Rc=-2.4),
        Mirror("ETMY", Rc=2.5)
    ]
)
ifo.connect(ifo.L0.n1, ifo.BS.n1, L=0.5)
ifo.connect(ifo.BS.n3, ifo.ITMX.n1, L=1.0)
ifo.connect(ifo.ITMX.n2, ifo.ETMX.n1, L=2.0)
ifo.connect(ifo.BS.n2, ifo.ITMY.n1, L=1.0)
ifo.connect(ifo.ITMY.n2, ifo.ETMY.n1, L=2.0)

ifo.add(Cavity("cavXARM", ifo.ITMX.n2.o, ifo.ITMX.n2.i))
ifo.add(Cavity("cavYARM", ifo.ITMY.n2.o, ifo.ITMY.n2.i))

ifo.L0.n1.o.q = BeamParam(q=(-1.2 + 1.4j))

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

gauss* g1 L0 nL0 -1.2 1.4

trace 8
noxaxis
yaxis re:im
""")

ttu.compare_tracing_results(ifo, base)
