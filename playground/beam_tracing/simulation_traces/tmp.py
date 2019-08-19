import finesse
from finesse.utilities.xaxis import xaxis

ifo = finesse.parse("""
l l1 1 0 n0
s s1 0 n0 n1
mod eo1 100M .1 1 pm n1 n2
s s2 1 n2 n3
m m1 0.99 0.01 0 n3 n4
s s3 1 n4 n5
m m2 0.99 0.01 0 n5 n6
attr m1 Rc -10
attr m2 Rc 10

xaxis m1 phi lin 0 10M 100
maxtem 2
cav cav1 m1 n4 m2 n5

ad R 0 n3 # amplitude detector for reflected field at carrier frequency
ad C 0 n5 # amplitude detector for circulating field at carrier frequency
ad Cp1 $eo1.f n5 # amplitude detector for circulating field at frequency = tracking mod freq. of eo1 (upper sideband)
ad Cm1 $-1*eo1.f n5 # amplitude detector for circulating field at frequency = -1 * tracking mod freq. of eo1 (lower sideband)
ad T 0 n6 # amplitude detector for transmitted field at carrier frequency
""")

print(ifo.mode_index_map)
#out = xaxis(ifo.m1.phi, 0, 180, 100)

