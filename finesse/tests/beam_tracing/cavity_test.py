from finesse import Model
from finesse.components import Laser, Mirror, Beamsplitter, Cavity
from finesse import BeamParam

def fabry_perot():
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
    print("Cavity path = {}".format(fpc.full_path()))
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

def triangular():
    ifo = Model()
    lsr = Laser('lsr')
    input_coupler = Beamsplitter('ic1')
    output_coupler = Beamsplitter('oc1')
    high_reflector = Beamsplitter('hr1', alpha=45.0, Rc=-4.0)
    ifo.add([lsr, input_coupler, output_coupler, high_reflector])
    ifo.connect(lsr, 1, input_coupler, 1, L=0.2)
    ifo.connect(input_coupler, 3, output_coupler, 3, L=1.0)
    ifo.connect(output_coupler, 4, high_reflector, 2, L=1.0)
    ifo.connect(high_reflector, 1, input_coupler, 4, L=1.0)
    imc = Cavity('imc', input_coupler.nodes.n3o, input_coupler.nodes.n4i)
    input_coupler.nodes.n3o.q = BeamParam(q=(-0.5 + 1.2j))
    ifo.add(imc)
    print("Cavity path = {}".format(imc.full_path()))
    print("Round-trip ABCD matrix of cavity = \n{}".format(imc.ABCD))
    print("Eigenmode of cavity = {}".format(imc.eigenmode))
    if imc.is_stable:
        print("Cavity is stable with g = {}".format(imc.stability))
    print("Cavity power = {}".format(imc.power))
    print("Cavity loss = {}".format(imc.loss))
    print("Cavity finesse = {}".format(imc.finesse))
    print("Cavity FSR = {} Hz".format(imc.FSR))
    print("Cavity FWHM = {} Hz".format(imc.FWHM))
    print("q at node etm.n1i = {}".format(input_coupler.nodes.n4i.q))

def main():
    print("Running Fabry-Perot cavity tests")
    print("--------------------------------")
    fabry_perot()
    print("--------------------------------")
    print("Running triangular cavity tests")
    print("-------------------------------")
    triangular()

if __name__ == "__main__":
    main()
