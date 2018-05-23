from finesse.components import Laser, Mirror
from finesse import Model, BeamParam

def main():
    # define components
    ifo = Model()
    lsr = Laser('lsr')
    itm = Mirror('itm', Rc=-2.5)
    etm = Mirror('etm', Rc=2.5)
    # add to the model
    ifo.add(lsr)
    ifo.add(itm)
    ifo.add(etm)
    ifo.connect(lsr, 1, itm, 1, L=0.2)
    ifo.connect(itm, 2, etm, 1, L=1.0)
    # trace beam
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=etm.nodes.n1i
    )
    trace.plot(show=False, filename='finesse3_trace.png')

if __name__ == '__main__':
    main()
