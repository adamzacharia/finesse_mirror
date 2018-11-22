from finesse.components import Beamsplitter, Cavity, Laser, Lens, Mirror, Modulator
from finesse.gaussian import BeamParam
from finesse.model import Model

def make_model():
    model = Model()
    model.chain(
        Laser("L0"),
        Mirror("ITM", rc=-1934.0),
        {'L':3994.4692},
        Mirror("ETM", rc=2245.0)
    )
    return model

def add_cavity(model):
    model.add(Cavity("cav", model.ITM.nodes.n2o, model.ITM.nodes.n2i))

def main():
    model = make_model()
    add_cavity(model)
    print(model.cav.ABCD)
    print(model.cav.stability)
    print(model.cav.eigenmode)

if __name__ == "__main__":
    main()
