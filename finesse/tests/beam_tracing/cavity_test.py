from finesse import Model
from finesse.components import Laser, Mirror, Cavity
from finesse import BeamParam

def main():
    ifo = Model()
    lsr = Laser('lsr')
    itm = Mirror('itm', R=0.99, T=0.01, Rc=-2.5)
    etm = Mirror('etm', R=0.99, T=0.01, Rc=2.5)
    ifo.add(lsr)
    ifo.add(itm)
    ifo.add(etm)
    ifo.connect(lsr, 1, itm, 1, L=0.2)
    ifo.connect(itm, 2, etm, 1, L=1.0)
    fpc = Cavity('fpc', itm.nodes.n2o, itm.nodes.n2i)
    itm.nodes.n2o.q = BeamParam(q=(-0.5 + 1.2j))
    ifo.add(fpc)
    print("Round-trip ABCD matrix of cavity = \n{}".format(fpc.ABCD))
    print("Eigenmode of cavity = {}".format(fpc.eigenmode))
    if fpc.is_stable:
        print("Cavity is stable with g = {}".format(fpc.stability))
    print("Cavity power = {}".format(fpc.power))
    print("Cavity loss = {}".format(fpc.loss))
    print("Cavity finesse = {}".format(fpc.finesse))
    print("Cavity FSR = {} Hz".format(fpc.FSR))
    print("Cavity FWHM = {} Hz".format(fpc.FWHM))
    print("q at node etm.n1i = {}".format(itm.nodes.n2i.q))

if __name__ == "__main__":
    main()
