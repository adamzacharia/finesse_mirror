import finesse
from finesse.components import Cavity

model = finesse.parse("""
l L0 P=1

s s0 L0.p1 ITM.p1

m ITM R=0.99 T=0.01 Rc=inf
s CAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01 Rc=10

#maxtem 4

cav FP ITM.p2.o ITM.p2.i

xaxis &L0.f (-100M) 100M 2000 lin

ad ad00 ETM.p1.i n=0 m=0 f=&L0.f
ad ad02 ETM.p1.i n=0 m=2 f=&L0.f
pd C ETM.p1.i
""")
ifo = model.model
ifo.maxtem = 2
ifo.L0.p1.o.q = -0.4 + 2j

model.run().plot(logy=True)

