import finesse

from finesse.components import Laser, Nothing
from finesse.model import Model

ifo = Model()
ifo.homs.append('00')
l1 = Laser('l1')
n1 = Nothing("n1")

ifo.add(l1)
ifo.add(n1)
ifo.connect(l1, 1, n1, 1)

print(l1.nodes.n1o)
print(ifo.spaces.s_l1_n1.nodes.n1i)
print(l1.nodes.n1i)
print(ifo.spaces.s_l1_n1.nodes.n1o)

assert(l1.nodes.n1o == ifo.spaces.s_l1_n1.nodes.n1i)
assert(l1.nodes.n1i == ifo.spaces.s_l1_n1.nodes.n1o)

carrier = ifo.build()

with carrier:
    pass