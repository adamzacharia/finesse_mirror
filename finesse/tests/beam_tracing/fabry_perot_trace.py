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

    attr itm Rc -2.5
    attr etm Rc 2.5
    """)
    base.beamTrace(
        q_in=BeamParam(w0=5e-4, z=-1.0),
        from_node='n0',
        to_node='n4'
    ).plot(show=False, filename='pykat_trace.png')
    #return zs_p, ws_p, gs_p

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
    ifo.connect(itm, 2, etm, 1, L=1.0)
    # trace beam
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = ifo.beam_trace_path(
        q_in=q_in,
        from_node=lsr.nodes.n1o,
        to_node=etm.nodes.n1i
    )
    trace.plot(show=False, filename='finesse3_trace.png')
    #return zs_f, ws_f, gs_f

def main():
    import matplotlib.pyplot as plt
    pykat_version_trace()
    finesse3_version_trace()
    #zs_p, ws_p, gs_p = pykat_version_trace()
    #zs_f, ws_f, gs_f = finesse3_version_trace()
    #fig, axes = plt.subplots(2, 1, sharex=True)
    #axes[0].plot(zs_p, ws_p, linestyle='-', color='r',
    #             label="Pykat beam tracing")
    #axes[0].plot(zs_f, ws_f, linestyle='--', color='r',
    #             label="Finesse3 beam tracing")
    #axes[1].plot(zs_p, gs_p, linestyle='-', color='b',
    #             label="Pykat beam tracing")
    #axes[1].plot(zs_f, gs_f, linestyle='--', color='b',
    #             label="Finesse3 beam tracing")
    #axes[1].set_xlabel('Distance [m]')
    #axes[0].set_ylabel('Beam size [mm]')
    #axes[1].set_ylabel('Gouy phase [deg]')
    #axes[0].legend()
    #axes[1].legend()
    #fig.savefig('pykat_finesse_beam_trace_comp.png')

if __name__ == '__main__':
    main()
