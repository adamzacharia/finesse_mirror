from finesse.components import Laser, Mirror
from finesse import Model

ifo = Model()

lsr = Laser('lsr')
m1 = Mirror('m1')
m2 = Mirror('m2')
m1.Rc = -2.5
m2.Rc = 2.5

ifo.add(lsr)
ifo.add(m1)
ifo.add(m2)
ifo.connect(lsr, 1, m1, 1, L=0.2)
ifo.connect(m1, 2, m2, 1, L=1.0, nr=1.4)

#print(ifo.cavity_eigenmode(
#    m1.nodes['2o'],
#    m2.nodes['1i']
#))
#print(ifo.ABCD(
#    lsr.nodes['1o'],
#    m2.nodes['2o']
#))
from pykat.optics.gaussian_beams import BeamParam
qin = BeamParam(w0=5e-4, z=-1.0)
trace = ifo.beam_trace(qin, lsr.nodes['1o'], m2.nodes['2o'])
#for key, value in trace.data.items():
#    print(key)
#    print(value)
trace.plot()

#print(m1.ABCD(
#    from_node=m1.nodes['2i'],
#    to_node=m1.nodes['1o'],
#))
#print(m1.node('1i').attached_space(ifo).ABCD(
#    from_node=lsr.node('1o'),
#    to_node=m1.node('1i'),
#))
