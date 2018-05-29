import numpy as np
import pykat
from finesse.components import Laser, Mirror, Isolator
from finesse.model import Model

ifo = Model()

ifo.homs.append('00')

l1 = Laser('l1', 1, 0)
isol = Isolator("isol", 4)
m1 = Mirror("m1", R=1, T=0)

ifo.add(l1)
ifo.add(isol)
ifo.add(m1)

ifo.connect(l1, 1, isol, 1)
ifo.connect(isol, 2, m1, 1)

carrier, _ = ifo.build()

print("Frequencies present:")
for name, freq in ifo.frequencies.items():
    print("{}: {}Hz, order {}".format(name, freq.f, freq.order))

with carrier:
    carrier.run()
    out = carrier.out / np.sqrt(2)

print("\nCMatrix:")
print(out[::])

kat = pykat.finesse.kat()
kat.verbose = False
kat.parse("""
    l laser 1 0 nlaser
    s s0 0 nlaser nisol1
    isol isol 4 nisol1 nisol2
    s s1 0 nisol2 ncavin
    m m1 1 0 0 ncavin ncav1
    xaxis laser f lin 0 0 1
    yaxis lin abs:deg
""")

# Pairs of (node_name, reverse_order)
ad_nodes = [("laser", True), ("isol1", True), ("isol2", True),
            ("cavin", False), ("cav1", False)]
ads = []
for node, reverse in ad_nodes:
    for name, freq in ifo.frequencies.items():
        kat.parse("""
                    ad ad{node}_{name} {freq} n{node}
                    ad ad{node}_{name}* {freq} n{node}*
                  """.format(node=node, freq=freq.f, name=name)
                  )
        if reverse:
            ads.append("ad{node}_{name}".format(node=node, name=name))
        else:
            ads.append("ad{node}_{name}*".format(node=node, name=name))
    for name, freq in ifo.frequencies.items():
        if reverse:
            ads.append("ad{node}_{name}*".format(node=node, name=name))
        else:
            ads.append("ad{node}_{name}".format(node=node, name=name))

kat_out = kat.run()

kat_out = kat_out[ads][:, 0]
print("\nFinesse:")
print(kat_out[::])

tol = 1e-10
print("\nAll Close:")
print(np.allclose(out, kat_out, tol, tol))

