import sys
sys.path.append('../')
from pyfinesse.components import Laser, Mirror
from pyfinesse.model import Model

ifo = Model()

ifo.homs.append('00')
ifo.homs.append('00')

l1 = Laser('l1')
m1 = Mirror("m1", R=0.9, T=0.1)
m2 = Mirror("m2", R=1,   T=0)

ifo.add(l1)
ifo.add(m1)
ifo.add(m2)

ifo.connect(l1, 1, m1, 1)
ifo.connect(m1, 2, m2, 1)

ifo.build()

#ifo.printMatrix()

out = ifo.step()

print(out)
