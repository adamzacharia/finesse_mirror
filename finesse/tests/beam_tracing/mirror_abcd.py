from finesse.components import Laser, Mirror
from finesse import Model

def compute_itm_ABCDs(_itm):
    return (
        _itm.ABCD(_itm.nodes.n1i, _itm.nodes.n2o),
        _itm.ABCD(_itm.nodes.n1i, _itm.nodes.n1o)
    )

def compute_etm_ABCDs(_etm):
    return (
        _etm.ABCD(_etm.nodes.n1i, _etm.nodes.n2o),
        _etm.ABCD(_etm.nodes.n1i, _etm.nodes.n1o)
    )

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
    itm_ABCD_trns, itm_ABCD_refl = compute_itm_ABCDs(itm)
    etm_ABCD_trns, etm_ABCD_refl = compute_etm_ABCDs(etm)
    print(f"ITM Transmitted ABCD = \n{itm_ABCD_trns}")
    print(f"ITM Reflected ABCD = \n{itm_ABCD_refl}")
    print(f"ETM Transmitted ABCD = \n{etm_ABCD_trns}")
    print(f"ETM Reflected ABCD = \n{etm_ABCD_refl}")

if __name__ == '__main__':
    main()
