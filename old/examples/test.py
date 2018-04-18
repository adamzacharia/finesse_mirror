import sys
sys.path.append("../../")
from pyfinesse import finesse
import pickle
import matplotlib.pyplot as plt
kat = finesse.kat()
kat.parse("""
l laser 100 0 n1
s s1 10 n1 nbsin
bs bs1 0.5 0.5 0 45 nbsin nbsy nbsx nbsout

# X arm
s sx 1 nbsx nitmx
m ITMx 0.99 0.01 0 nitmx ncavx1
s scavx 3995 ncavx1 ncavx2
m ETMx 0.99 0.01 0 ncavx2 netmx

# Y arm
s sy 1 nbsy nitmy
m ITMy 0.99 0.01 0 nitmy ncavy1
s scavy 3995 ncavy1 ncavy2
m ETMy 0.99 0.01 0 ncavy2 netmy

s sout 2 nbsout nout
pd pdo nout

xaxis ETMx R lin 0 1 400
""")
with open("graph.pickle", "wb") as file:
    pickle.dump(kat.graph, file)
plt.figure()
kat.draw()
plt.show()
