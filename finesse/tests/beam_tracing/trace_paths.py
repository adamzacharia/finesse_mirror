import matplotlib.pyplot as plt
from finesse.components import Laser, Mirror, Beamsplitter
from finesse import Model, BeamParam
import pykat
import pykat.optics.gaussian_beams as gb

def compare_plot(zs, ws_f, gs_f, ws_p, gs_p):
    fig, axes = plt.subplots(2, 2, sharex=True)
    axes[0, 0].plot(zs, ws_f, linestyle='-', color='r',
                    label=r'Finesse 3.0 trace')
    axes[0, 0].plot(zs, ws_p, linestyle='--', color='r',
                    label=r'Pykat trace')
    axes[1, 0].plot(zs, gs_f, linestyle='-', color='b',
                    label=r'Finesse 3.0 trace')
    axes[1, 0].plot(zs, gs_p, linestyle='--', color='b',
                    label=r'Pykat trace')

    axes[0, 1].plot(zs, (ws_f - ws_p)/ws_p)
    axes[0, 1].set_ylabel('beamsize relative error')
    axes[1, 1].plot(zs, (gs_f - gs_p)/gs_p)
    axes[1, 1].set_ylabel('gouy phase relative error')

    axes[0, 0].legend()
    axes[1, 0].legend()
    axes[0, 0].set_ylabel('beamsize [mm]')
    axes[1, 0].set_xlabel('z [m]')
    axes[1, 1].set_xlabel('z [m]')
    axes[1, 0].set_ylabel('gouy phase [deg]')
    fig.tight_layout()
    return fig, axes

def finesse_fabry_perot():
    ifo = Model()
    lsr = Laser('lsr')
    itm = Mirror('itm', Rc=-2.5)
    etm = Mirror('etm', Rc=2.5)
    ifo.add([lsr, itm, etm])
    ifo.connect(lsr, 1, itm, 1, L=0.2)
    ifo.connect(itm, 2, etm, 1, L=1.0)
    return ifo

def pykat_fabry_perot():
    base = pykat.finesse.kat()
    base.verbose = False
    base.noxaxis = True
    base.parse("""
    l lsr 1 0 n0
    s s1 0.2 n0 n1
    m itm 0.5 0.5 0 n1 n2
    s s2 1 n2 n3
    m etm 0.5 0.5 0 n3 n4

    attr itm Rc -2.5
    attr etm Rc 2.5
    """)
    return base

def finesse_michelson():
    ifo = Model()
    lsr = Laser('lsr')
    bsp = Beamsplitter('bsp')
    itmx = Mirror('itmx', Rc=-2.5)
    etmx = Mirror('etmx', Rc=2.5)
    itmy = Mirror('itmy', Rc=-2.5)
    etmy = Mirror('etmy', Rc=2.5)
    comps = [lsr, bsp, itmx, etmx, itmy, etmy]
    ifo.add(comps)
    ifo.connect(lsr, 1, bsp, 1, L=0.2)
    ifo.connect(bsp, 2, itmy, 1, L=0.4)
    ifo.connect(bsp, 3, itmx, 1, L=0.4)
    ifo.connect(itmy, 2, etmy, 1, L=1.0)
    ifo.connect(itmx, 2, etmx, 1, L=1.0)
    return ifo

def pykat_michelson():
    base = pykat.finesse.kat()
    base.verbose = False
    base.noxaxis = True
    base.parse("""
    l lsr 1 0 n0
    s s1 0.2 n0 n1
    bs bsp 0.5 0.5 0 0 n1 n2 n3 n4
    # YArm
    s sn 0.4 n2 nn1
    m itmy 0.5 0.5 0 nn1 nn2
    s sy 1.0 nn2 nn3
    m etmy 0.5 0.5 0 nn3 nn4
    # XArm
    s se 0.4 n3 ne1
    m itmx 0.5 0.5 0 ne1 ne2
    s sx 1.0 ne2 ne3
    m etmx 0.5 0.5 0 ne3 ne4

    attr itmx Rc -2.5
    attr itmy Rc -2.5
    attr etmx Rc 2.5
    attr etmy Rc 2.5
    """)
    return base

def finesse_triangular():
    ifo = Model()
    lsr = Laser('lsr')
    input_coupler = Beamsplitter('ic')
    output_coupler = Beamsplitter('oc')
    high_reflector = Beamsplitter('hr', alpha=45.0, Rc=-4.0)
    comps = [lsr, input_coupler, output_coupler, high_reflector]
    ifo.add(comps)
    ifo.connect(lsr, 1, input_coupler, 1, L=0.2)
    ifo.connect(input_coupler, 3, output_coupler, 3, L=1.0)
    ifo.connect(output_coupler, 4, high_reflector, 2, L=1.0)
    ifo.connect(high_reflector, 1, input_coupler, 4, L=1.0)
    return ifo

def pykat_triangular():
    base = pykat.finesse.kat()
    base.verbose = False
    base.noxaxis = True
    base.parse("""
    l lsr 1 0 n0
    s s1 0.2 n0 nic1
    bs ic 0.5 0.5 0 0 nic1 nic2 nic3 nic4

    s s2 1 nic3 noc3
    bs oc 0.5 0.5 0 0 noc1 noc2 noc3 noc4

    s s3 1 noc4 nhr2
    bs hr 0.5 0.5 0 45 nhr1 nhr2 nhr3 nhr4

    s s4 1 nhr1 nic4

    attr hr Rc -4.0
    """)
    return base

def fabry_perot_test():
    ### finesse 3
    fp_finesse = finesse_fabry_perot()
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = fp_finesse.beam_trace_path(
        q_in=q_in,
        from_node=fp_finesse.lsr.nodes.n1o,
        to_node=fp_finesse.etm.nodes.n1i
    )[0]
    zs, ws, gs = trace.plot(show=False)
    ### pykat
    fp_pykat = pykat_fabry_perot()
    q_in_ = gb.BeamParam(w0=5e-4, z=-1.0)
    zs_, ws_, gs_ = fp_pykat.beamTrace(q_in_, 'n0', 'n3').plot()
    ### compare
    fig = compare_plot(zs, ws, gs, ws_, gs_)[0]
    fig.savefig('pykat_finesse_fp_test.png')

def triangular():
    ### finesse 3
    t_finesse = finesse_triangular()
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace = t_finesse.beam_trace_path(
        q_in=q_in,
        from_node=t_finesse.lsr.nodes.n1o,
        to_node=t_finesse.ic.nodes.n4i
    )[0]
    zs, ws, gs = trace.plot(show=False, filename='triangular.png')
    ### pykat
    t_pykat = pykat_triangular()
    q_in_ = gb.BeamParam(w0=5e-4, z=-1.0)
    zs_, ws_, gs_ = t_pykat.beamTrace(q_in_, 'n0', 'nic4').plot()
    ### compare
    fig = compare_plot(zs, ws, gs, ws_, gs_)[0]
    fig.savefig('pykat_finesse_tri_test.png')

def michelson_test():
    ### finesse 3
    m_finesse = finesse_michelson()
    q_in = BeamParam(w0=5e-4, z=-1.0)
    trace_lsr_to_etmx = m_finesse.beam_trace_path(
        q_in=q_in,
        from_node=m_finesse.lsr.nodes.n1o,
        to_node=m_finesse.etmx.nodes.n1i
    )[0]
    zsx, wsx, gsx = trace_lsr_to_etmx.plot(show=False)
    trace_lsr_to_etmy = m_finesse.beam_trace_path(
        q_in=q_in,
        from_node=m_finesse.lsr.nodes.n1o,
        to_node=m_finesse.etmy.nodes.n1i
    )[0]
    zsy, wsy, gsy = trace_lsr_to_etmy.plot(show=False)
    ### pykat
    m_pykat = pykat_michelson()
    q_in_ = gb.BeamParam(w0=5e-4, z=-1.0)
    zsx_, wsx_, gsx_ = m_pykat.beamTrace(q_in_, 'n0', 'ne3').plot()
    zsy_, wsy_, gsy_ = m_pykat.beamTrace(q_in_, 'n0', 'nn3').plot()
    ### compare
    figx = compare_plot(zsx, wsx, gsx, wsx_, gsx_)[0]
    figy = compare_plot(zsy, wsy, gsy, wsy_, gsy_)[0]
    figx.savefig('pykat_finesse_michelson_xarm_test.png')
    figy.savefig('pykat_finesse_michelson_yarm_test.png')

if __name__ == '__main__':
    fabry_perot_test()
    #triangular()
    michelson_test()
