import numpy as np
import pykat
from finesse.components import Laser, Mirror, Modulator
from finesse.model import Model

ifo = Model()

ifo.homs.append('00')

l1 = Laser('l1', 1, 0)
mod = Modulator("mod", 10, 0.6, 2, "pm", 12)

ifo.add(l1)
ifo.add(mod)

ifo.connect(l1, 1, mod, 1)

carrier, _ = ifo.build()

print("Frequencies present:")
for name, freq in ifo.frequencies.items():
    print("{}: {}Hz, order {}".format(name, freq.f, freq.order))

with carrier:
    carrier.run()
    out = carrier.out / np.sqrt(2)

print("\nCMatrix:")
print(out[-5::])

kat = pykat.finesse.kat()
kat.verbose = False
kat.parse("""
    l laser 1 0 nlaser
    s s0 0 nlaser nmod1
    mod mod 10 0.6 2 pm 12 nmod1 nmod2
    xaxis laser f lin 0 0 1
    yaxis lin abs:deg
""")

# Pairs of (node_name, reverse_order)
ad_nodes = [("laser", True), ("mod1", False), ("mod2", False)]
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

try:
    kat_out = kat.run()
except:
    print(pykat.lastErrorKat)

kat_out = kat_out[ads][:, 0]
print("\nFinesse:")
print(kat_out[-5::])

tol = 1e-10
print("\nAll Close (all frequencies):")
print(np.allclose(out, kat_out, tol, tol))
