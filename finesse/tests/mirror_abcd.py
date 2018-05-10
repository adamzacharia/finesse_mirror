from finesse.components import Laser, Mirror
from finesse import Model

ifo = Model()

lsr = Laser('lsr')
m1 = Mirror('m1')
m2 = Mirror('m2')
m1.Rc = -2.5
m2.Rc = 3.0

ifo.add(lsr)
ifo.add(m1)
ifo.add(m2)
ifo.connect(lsr, 1, m1, 1)
ifo.connect(m1, 2, m2, 1)

print(m1.ABCD(
    from_node=m1.nodes['1i'],
    to_node=m1.nodes['2o'],
    model=ifo
))
#print(m1.node('1i').attached_space(ifo).ABCD(
#    from_node=lsr.node('1o'),
#    to_node=m1.node('1i'),
#    model=ifo
#))
