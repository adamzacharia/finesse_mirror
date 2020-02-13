import numpy as np
import finesse

finesse.plotting.init()

model = finesse.parse(
    """
l L0 P=1

s s0 L0.p1 ITM.p1

m ITM R=0.99 T=0.01 Rc=-10
s CAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01 Rc=10

modes even maxtem=4

gauss gL0 L0.p1.o q=(-0.2+2.5j)
cav FP ITM.p2.o ITM.p2.i
"""
)
ifo = model.model

Msol = finesse.analysis.abcd(
    ifo, path=ifo.path(ifo.ITM.p2.o, ifo.ITM.p2.i), direction="x", symbolic=True
)

q = ifo.FP.eigenmode.q
q2 = finesse.gaussian.transform_beam_param(Msol.M, q, symbolic=True)

print(q2.eval(ETM_Rcx=np.linspace(8, 20, 100), CAV_L=np.linspace(1, 2, 100)))

# print(Msol.eval(ETM_Rcx=np.linspace(8, 20, 100)))
