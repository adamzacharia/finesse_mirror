import numpy as np
from finesse.components import Beamsplitter, Cavity, Laser, Lens, Mirror, Modulator
from finesse.gaussian import BeamParam
from finesse.model import Model

def make_model(itmRc, etmRc, L):
    model = Model()
    L0 = Laser("L0")
    ITM = Mirror("ITM", T=0.014, L=37.5e-6, Rc=itmRc)
    ETM = Mirror("ETM", T=5e-6, L=37.5e-6, Rc=etmRc)
    model.add([L0, ITM, ETM])
    model.connect(L0.n1, ITM.n1)
    model.connect(ITM.n2, ETM.n1, L=L)
    return model

def add_cavity(model):
    model.add(Cavity("cav", model.ITM.n2.o, model.ITM.n2.i))

def analytic_rt_abcd(itmRc, etmRc, L):
    Ms = np.matrix([[1.0, L], [0.0, 1.0]])
    Metm_refl = np.matrix([[1.0, 0.0], [-2.0/etmRc, 1.0]])
    Mitm_refl = np.matrix([[1.0, 0.0], [2.0/itmRc, 1.0]])
    return Ms * Metm_refl * Ms * Mitm_refl

def main():
    ITM_ROC = -1934.0
    ETM_ROC = 2245.0
    L = 3994.4692
    model = make_model(ITM_ROC, ETM_ROC, L)
    add_cavity(model)
    print(model.cav.ABCD)
    print(analytic_rt_abcd(ITM_ROC, ETM_ROC, L))
    print(model.cav.stability)
    print(model.cav.eigenmode)

if __name__ == "__main__":
    main()
