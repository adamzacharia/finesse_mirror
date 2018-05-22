from finesse import Model
from finesse.components import Laser, Mirror, Cavity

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
    fpc = Cavity('fpc', itm.nodes.n2o, itm.nodes.n2i)
    ifo.add(fpc)
    print(fpc.ABCD)
    print(fpc.eigenmode)
    if fpc.is_stable: print(fpc.stability)

if __name__ == "__main__":
    main()
