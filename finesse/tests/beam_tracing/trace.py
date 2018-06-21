from finesse import Model, BeamParam
from finesse.components import Cavity, Laser, Mirror, Beamsplitter

def main():
    ifo = Model()
    lsr = Laser('lsr')
    bsp = Beamsplitter('bsp', Rc=-3.0)
    itm = Mirror('itm', Rc=-2.5)
    etm = Mirror('etm', Rc=2.5)
    ifo.add(lsr)
    ifo.add(bsp)
    ifo.add(itm)
    ifo.add(etm)
    ifo.connect(lsr, 1, bsp, 1, L=0.2)
    ifo.connect(bsp, 2, itm, 1, L=0.4)
    ifo.connect(itm, 2, etm, 1, L=1.0)
    ifo.add(Cavity('fpc', itm.nodes.n2o, itm.nodes.n2i))
    lsr.nodes.n1o.q = BeamParam(q=(-1.0 + 1.2j))
    ifo.beam_trace(cavs=[ifo.fpc])
    for node in ifo.network:
        print("{}.q = {}".format(node, node.q))

if __name__ == '__main__':
    main()
