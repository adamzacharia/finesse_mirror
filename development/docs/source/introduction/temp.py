import pykat
from pykat import finesse
import matplotlib.pyplot as plt
pykat.style.use('default')

base = finesse.kat()
base.parse("""
l lsr 1 0 n0
s s1 1 n0 n1
m itm 0.9 0.1 0 n1 n2
s sc 1 n2 n3
m etm 0.9 0.1 0 n3 n4

pd pd_refl n1
pd pd_trans n4
pd pd_circ n2

xaxis etm phi lin -450 90 1000
yaxis lin abs
""")
out = base.run()
out.plot(filename="sample_resonances.png")