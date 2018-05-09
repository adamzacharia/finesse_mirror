import finesse
from finesse.components import Laser, Mirror
from finesse import Model

ifo = Model()

lsr = Laser('lsr')
m1 = Mirror('m1')
m1.Rc = 2.5

ifo.add(lsr)
ifo.add(m1)
ifo.connect(lsr, 1, m1, 1)

#print(m1.ABCD(1, 2))