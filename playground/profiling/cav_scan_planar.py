import cProfile
import pstats

import finesse

model = finesse.parse("""
l L0 P=1 f=0

s s0 L=0 portA=L0.p1 portB=ITM.p1

m ITM (
    R=0.99
    T=0.01
)
s CAV ITM.p2 ETM.p1 L=1
m ETM (
    0.99
    0.01
)

xaxis &ITM.phi (-180) 180 1000 lin

pd C ETM.p1.i
""")

cProfile.run("model.run()", "cav_scan_planar.prof")
p = pstats.Stats("cav_scan_planar.prof")
p.sort_stats("time")
p.print_stats(25)

