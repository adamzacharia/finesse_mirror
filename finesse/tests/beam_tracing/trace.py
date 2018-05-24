from finesse import Model, BeamParam
from finesse.components import Laser, Mirror

def main():
    ifo = Model()
    lsr = Laser('lsr')
    itm = Mirror('itm', Rc=-2.5)
    etm = Mirror('etm', Rc=2.5)
    ifo.add(lsr)
    ifo.add(itm)
    ifo.add(etm)
    ifo.connect(lsr, 1, itm, 1, L=0.2)
    ifo.connect(itm, 2, etm, 1, L=1.0)
    lsr.nodes.n1o.q = BeamParam(q=(-1.0 + 1.2j))
    ifo.beam_trace()

if __name__ == '__main__':
    main()
