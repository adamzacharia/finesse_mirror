import cProfile
import pstats

import finesse

model = finesse.parse("""
l L0 P=1

s s0 L0.p1 ITM.p1 L=1

m ITM R=0.9 T=0.1 Rc=-2.5
s CAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01 Rc=2.5

attr ITM Rc -2.5
attr ETM Rc 2.5

maxtem 6

cav FP ITM.p2.o ITM.p2.i

xaxis &ETM.Rc 2.5 10 200
""")
ifo = model.model
ifo.create_mismatch(ifo.ITM.p1.i, w0_mm=15, z_mm=7)
ifo.add_all_ad(ifo.ETM.p2.o, 0)

cProfile.run("model.run()", "mismatched_cav_scan_profile.prof")
p = pstats.Stats("mismatched_cav_scan_profile.prof")
p.sort_stats("time")
p.print_stats(25)

