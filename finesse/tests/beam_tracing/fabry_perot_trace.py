def pykat_version_trace():
    from pykat import finesse
    from pykat.optics.gaussian_beams import BeamParam
    base = finesse.kat()
    base.noxaxis = True
    base.verbose = False
    base.parse("""
    l lsr 1 0 n0
    s s1 0.2 n0 n1
    m itm 0.5 0.5 0 n1 n2
    s sc 1.0 n2 n3
    m etm 0.5 0.5 0 n3 n4
    """)
    base.beamTrace(
        q_in=BeamParam(w0=5e-4, z=-1.0),
        from_node='n0',
        to_node='n4'
    ).plot(filename='pykat_trace.png')

def finesse3_version_trace():
    from finesse.components import Laser, Mirror
    from finesse import Model, BeamParam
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
    ifo.connect(itm, 2, etm, 1, L=1.0, nr=1.1)
    # trace beam
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=etm.nodes.n1i
    )
    trace.plot(filename='finesse3_trace.png')

def main():
    pykat_version_trace()
    finesse3_version_trace()

if __name__ == '__main__':
    main()
