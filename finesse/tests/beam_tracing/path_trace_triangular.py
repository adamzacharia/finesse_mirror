import matplotlib.pyplot as plt
from finesse import Model
from finesse.components import Beamsplitter, Laser
from finesse.gaussian import BeamParam
import pykat
import pykat.optics.gaussian_beams as gb

def comparison_plot(zs, ws_f, gs_f, ws_p, gs_p):
    fig, axes = plt.subplots(2, 2, sharex=True)
    axes[0, 0].plot(zs, ws_f, linestyle='-', color='r',
                    label=r"Finesse 3 trace")
    axes[0, 0].plot(zs, ws_p, linestyle='--', color='r',
                    label=r"Pykat trace")
    axes[1, 0].plot(zs, gs_f, linestyle='-', color='b',
                    label=r"Finesse 3 trace")
    axes[1, 0].plot(zs, gs_p, linestyle='--', color='b',
                    label=r"Pykat trace")

    axes[0, 1].plot(zs, (ws_f - ws_p)/ws_p, color='k')
    axes[0, 1].set_ylabel("Beamsize relative error")
    axes[1, 1].plot(zs, (gs_f - gs_p)/gs_p, color='k')
    axes[1, 1].set_ylabel("Gouy phase relative error")

    axes[0, 0].legend()
    axes[1, 0].legend()
    axes[0, 0].set_ylabel("Beamsize [mm]")
    axes[1, 0].set_xlabel("Distance z [m]")
    axes[1, 1].set_xlabel("Distance z [m]")
    axes[1, 0].set_ylabel("Gouy phase [deg]")
    fig.tight_layout()
    return fig, axes

def finesse_triangular(L0, Lc1, Lc2, Lc3, Rc1, Rc2, Rc3):
    ifo = Model()
    lsr = Laser('lsr')
    m1 = Beamsplitter('m1', Rc=Rc1)
    m2 = Beamsplitter('m2', Rc=Rc2)
    m3 = Beamsplitter('m3', Rc=Rc3, alpha=45.0)
    ifo.add([lsr, m1, m2, m3])
    ifo.connect(lsr, 1, m1, 1, L=L0)
    ifo.connect(m1, 3, m2, 3, L=Lc1)
    ifo.connect(m2, 4, m3, 2, L=Lc2)
    ifo.connect(m3, 1, m1, 4, L=Lc3)
    return ifo

def pykat_triangular(L0, Lc1, Lc2, Lc3, Rc1, Rc2, Rc3):
    base = pykat.finesse.kat()
    base.verbose = False
    base.noxaxis = True
    base.parse("""
    l lsr 1 0 n0
    s s1 {l0} n0 nm1_1

    bs m1 0.5 0.5 0 0 nm1_1 nm1_2 nm1_3 nm1_4
    s sc1 {lc1} nm1_3 nm2_3
    bs m2 0.5 0.5 0 45 nm2_3 nm2_4 nm2_1 nm2_2
    s sc2 {lc2} nm2_4 nm3_2
    bs m3 0.5 0.5 0 45 nm3_1 nm3_2 nm3_3 nm3_4
    s sc3 {lc3} nm3_1 nm1_4

    attr m1 Rc {rc1}
    attr m2 Rc {rc2}
    attr m3 Rc {rc3}
    """.format(
        l0=L0, lc1=Lc1, lc2=Lc2, lc3=Lc3,
        rc1=Rc1, rc2=Rc2, rc3=Rc3
    ))
    return base

ft = finesse_triangular(0.2, 1.0, 1.0, 1.0, -2.5, 2.5, -2.4)
q_in = BeamParam(w0=5e-4, z=-1.0)
trace_f = ft.beam_trace_path(
    q_in=q_in,
    from_node=ft.lsr.nodes.n1o,
    to_node=ft.m2.nodes.n4o
)[0]
zs_f, ws_f, gs_f = trace_f.plot(show=False, filename="finesse3_trace_triangular.png")

pt = pykat_triangular(0.2, 1.0, 1.0, 1.0, -2.5, 2.5, -2.4)
q_in_p = gb.BeamParam(w0=5e-4, z=-1.0)
zs_p, ws_p, gs_p = pt.beamTrace(q_in_p, 'n0', 'nm3_2').plot(filename="pykat_trace_triangular.png")

fig = comparison_plot(zs_f, ws_f, gs_f, ws_p, gs_p)[0]
fig.savefig("pykat_finesse_triangular_path_trace.png")
