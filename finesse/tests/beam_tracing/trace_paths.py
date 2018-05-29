from finesse.components import Laser, Mirror, Beamsplitter
from finesse import Model, BeamParam

def fabry_perot_test():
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
    trace.plot(show=False, filename='fabry_perot_trace.png')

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
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=input_coupler.nodes.n4i
    )
    trace.plot(show=False, filename='triangular_trace.png')

def michelson_test():
    ifo = Model()
    lsr = Laser('lsr')
    bsp = Beamsplitter('bsp')
    itmx = Mirror('itmx', Rc=-2.5)
    etmx = Mirror('etmx', Rc=2.5)
    itmy = Mirror('itmy', Rc=-2.5)
    etmy = Mirror('etmy', Rc=2.5)
    ifo.add(lsr)
    ifo.add(bsp)
    ifo.add(itmx)
    ifo.add(etmx)
    ifo.add(itmy)
    ifo.add(etmy)
    ifo.connect(lsr, 1, bsp, 1, L=0.2)
    ifo.connect(bsp, 2, itmy, 1, L=0.4)
    ifo.connect(bsp, 3, itmx, 1, L=0.4)
    ifo.connect(itmy, 2, etmy, 1, L=1.0)
    ifo.connect(itmx, 2, etmx, 1, L=1.0)
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace_lsr_to_etmx = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=etmx.nodes.n1i
    )
    trace_lsr_to_etmx.plot(show=False, filename='michelson_beam_trace_lsr_to_etmx.png')
    trace_lsr_to_etmy = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=etmy.nodes.n1i
    )
    trace_lsr_to_etmy.plot(show=False, filename='michelson_beam_trace_lsr_to_etmy.png')

if __name__ == '__main__':
    fabry_perot_test()
    triangular()
    michelson_test()
