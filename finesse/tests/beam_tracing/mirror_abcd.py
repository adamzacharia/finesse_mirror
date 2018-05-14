from finesse.components import Laser, Mirror
from finesse import Model

def main():
    ifo = Model()
    # define components
    lsr = Laser('lsr')
    itm = Mirror('itm', Rc=-2.5)
    etm = Mirror('etm', Rc=2.5)
    # add to the model
    ifo.add(lsr)
    ifo.add(itm)
    ifo.add(etm)
    ifo.connect(lsr, 1, itm, 1, L=0.2)
    ifo.connect(itm, 2, etm, 1, L=1.0, nr=1.1)
    # compute ABCD matrices
    itm_ABCD_trns = itm.ABCD(itm.nodes.n1i, itm.nodes.n2o)
    itm_ABCD_refl = itm.ABCD(itm.nodes.n1i, itm.nodes.n1o)
    etm_ABCD_trns = etm.ABCD(etm.nodes.n1i, etm.nodes.n2o)
    etm_ABCD_refl = etm.ABCD(etm.nodes.n1i, etm.nodes.n1o)
    print(f"ITM Transmitted ABCD = {itm_ABCD_trns}")
    print(f"ITM Reflected ABCD = {itm_ABCD_refl}")
    print(f"ETM Transmitted ABCD = {etm_ABCD_trns}")
    print(f"ETM Reflected ABCD = {etm_ABCD_refl}")

if __name__ == '__main__':
    main()
