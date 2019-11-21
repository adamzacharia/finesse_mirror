import cProfile
import pstats

import finesse

model = finesse.parse("""
l L0 P=1

s s0 L0.p1 ITM.p1

m ITM R=0.99 T=0.01 Rc=inf
s CAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01 Rc=10 xbeta=20e-6

maxtem 12

gauss L0.p1.o q=(-0.2+2.5j)
cav FP ITM.p2.o ITM.p2.i

xaxis &ITM.phi (-180) (180) 800 lin

pd refl ITM.p1.o
pd circ ETM.p1.i
pd trns ETM.p2.o
""")

cProfile.run("model.run()", "mm_and_misalign.prof")
p = pstats.Stats("mm_and_misalign.prof")
p.sort_stats("time")
p.print_stats(25)
