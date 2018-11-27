import numpy as np
import pykat
from pykat import finesse
import pykat.ifo.aligo as aligo
from finesse.components import Beamsplitter, Cavity, Laser, Lens, Mirror, Modulator
from finesse.gaussian import BeamParam
from finesse.model import Model

def define_components():
    Mloss = 37.5e-6
    f1 = 9099471
    f2 = 45497355
    TLY_f = 34.5e3
    TLX_f = 34.5e3

    # Laser block
    L0 = Laser("L0", 125)
    jitter = Beamsplitter("jitter", R=1.0, T=0.0)

    mod1 = Modulator("mod1", f1, 0.18, mod_type="pm")
    mod2 = Modulator("mod2", f2, 0.18, mod_type="pm")

    # IMC block
    MC1 = Beamsplitter("MC1", T=6e-3, L=0.0, alpha=44.59)
    MC2 = Beamsplitter("MC2", T=0.0, L=0.0, alpha=0.82, Rc=27.24)
    MC3 = Beamsplitter("MC3", T=6e-3, L=0.0, alpha=44.59)
    MC3AR = Beamsplitter("MC3AR", R=0.0, L=0.0, alpha=28.9661)

    # HAM2 block
    IM1 = Beamsplitter("IM1", T=0.0, L=0.0, alpha=53.0)
    IM2 = Beamsplitter("IM2", T=0.0, L=0.0, alpha=7.0, Rc=12.8)

    # TODO: add input faraday isolator

    IM3 = Beamsplitter("IM3", T=0.0, L=0.0, alpha=7.1, Rc=-6.24)
    IM4 = Beamsplitter("IM4", T=0.0, L=0.0, alpha=45.0)

    # PRC block
    PRMAR = Mirror("PRMAR", R=0.0, L=40e-6)
    PRM = Mirror("PRM", T=0.03, L=8.5e-6, Rc=11.009)
    PR2 = Beamsplitter("PR2", T=250e-6, L=Mloss, alpha=-0.79, Rc=-4.545)
    PR3 = Beamsplitter("PR3", T=0.0, L=Mloss, alpha=0.615, Rc=36.027)

    # BS block
    BS = Beamsplitter("BS", T=0.5, L=Mloss, alpha=45.0)
    BSAR1 = Beamsplitter("BSAR1", R=50e-6, L=0.0, alpha=-29.195)
    BSAR2 = Beamsplitter("BSAR2", R=50e-6, L=0.0, alpha=29.195)

    # YARM
    ITMY_lens = Lens("ITMY_lens", f=TLY_f)

    ITMYAR = Mirror("ITMYAR", R=0.0, L=20e-6)
    ITMY = Mirror("ITMY", T=0.014, L=Mloss, Rc=-1934.0)

    ETMY = Mirror("ETMY", T=5e-6, L=Mloss, Rc=2245.0)
    ETMYAR = Mirror("ETMYAR", R=0.0, L=500e-6)

    # XARM
    ITMX_lens = Lens("ITMX_lens", f=TLX_f)

    ITMXAR = Mirror("ITMXAR", R=0.0, L=20e-6)
    ITMX = Mirror("ITMX", T=0.014, L=Mloss, Rc=-1934.0)

    ETMX = Mirror("ETMX", T=5e-6, L=Mloss, Rc=2245.0)
    ETMXAR = Mirror("ETMXAR", R=0.0, L=500e-6)

    # SRC block
    SR3 = Beamsplitter("SR3", T=0.0, L=Mloss, alpha=0.785, Rc=35.972841)
    SR2 = Beamsplitter("SR2", T=0.0, L=Mloss, alpha=-0.87, Rc=-6.406)
    SRM = Mirror("SRM", T=0.2e-6, L=8.7e-6, phi=90.0, Rc=-5.6938)
    SRMAR = Mirror("SRMAR", R=0.0, L=50e-9)

    # TODO: add FI block

    # OMC block
    OMC_IC = Beamsplitter("OMC_IC", T=0.0076, L=10e-6, alpha=2.7609)
    OMC_OC = Beamsplitter("OMC_OC", T=0.0075, L=10e-6, alpha=4.004)
    OMC_CM1 = Beamsplitter("OMC_CM1", T=36e-6, L=10e-6, alpha=4.004, Rc=2.57321)
    OMC_CM2 = Beamsplitter("OMC_CM2", T=35.9e-6, L=10e-6, alpha=4.004, Rc=2.57369)

    return [
        L0, jitter, mod1, mod2,
        MC1, MC2, MC3, MC3AR,
        IM1, IM2, IM3, IM4,
        PRMAR, PRM, PR2, PR3,
        BS, BSAR1, BSAR2,
        ITMY_lens, ITMYAR, ITMY, ETMY, ETMYAR,
        ITMX_lens, ITMXAR, ITMX, ETMX, ETMXAR,
        SR3, SR2, SRM, SRMAR,
        OMC_IC, OMC_OC, OMC_CM1, OMC_CM2
    ]

def setup_spaces(model):
    nsilica = 1.44963098985906
    Larm = 3994.4692
    # Laser block
    model.connect(model.L0.n1, model.jitter.n1)
    model.connect(model.jitter.n2, model.mod1.n1, name="lmod1", L=1.0)
    model.connect(model.mod1.n2, model.mod2.n1, name="lmod2", L=1.0)
    # IMC block
    model.connect(model.mod2.n2, model.MC1.n1, name="sIMCin")
    model.connect(model.MC1.n3, model.MC2.n1, name="sMC1_MC2", L=16.24057)
    model.connect(model.MC2.n2, model.MC3.n1, name="sMC2_MC3", L=16.24057)
    model.connect(model.MC3.n3, model.MC3AR.n1, name="sMC3substrate", L=0.0845, nr=nsilica)
    model.connect(model.MC3.n2, model.MC1.n4, name="sMC3_MC1", L=0.465)
    # HAM2 block
    model.connect(model.MC3AR.n3, model.IM1.n1, name="sHAM2in", L=0.4282)
    model.connect(model.IM1.n2, model.IM2.n1, name="sIM1_IM2", L=1.2938)
    model.connect(model.IM2.n2, model.IM3.n1, name="sIM2_IM3", L=0.910)
    model.connect(model.IM3.n2, model.IM4.n1, name="sIM3_IM4", L=1.210)
    # PRC block
    model.connect(model.IM4.n2, model.PRMAR.n1, name="sPRCin", L=0.4135)
    model.connect(model.PRMAR.n2, model.PRM.n1, name="sPRMsub1", L=0.0737, nr=nsilica)
    model.connect(model.PRM.n2, model.PR2.n1, name="lp1", L=16.6107)
    model.connect(model.PR2.n2, model.PR3.n1, name="lp2", L=16.1647)
    model.connect(model.PR3.n2, model.BS.n1, name="lp3", L=19.5381)
    # BS block
    model.connect(model.BS.n3, model.BSAR1.n1, name="BSsub1", L=0.0687, nr=nsilica)
    model.connect(model.BS.n4, model.BSAR2.n1, name="BSsub2", L=0.0687, nr=nsilica)
    # YARM block
    model.connect(model.BS.n2, model.ITMY_lens.n1, name="ly1", L=5.0126)
    model.connect(model.ITMY_lens.n2, model.ITMYAR.n1, name="sITMY_th2")
    model.connect(model.ITMYAR.n2, model.ITMY.n1, name="ITMYsub", L=0.2, nr=nsilica)
    model.connect(model.ITMY.n2, model.ETMY.n1, name="LY", L=Larm)
    model.connect(model.ETMY.n2, model.ETMYAR.n1, name="ETMYsub", L=0.2, nr=nsilica)
    # XARM block
    model.connect(model.BSAR1.n3, model.ITMX_lens.n1, name="lx1", L=4.993)
    model.connect(model.ITMX_lens.n2, model.ITMXAR.n1, name="sITMX_th2")
    model.connect(model.ITMXAR.n2, model.ITMX.n1, name="ITMXsub", L=0.2, nr=nsilica)
    model.connect(model.ITMX.n2, model.ETMX.n1, name="LX", L=Larm)
    model.connect(model.ETMX.n2, model.ETMXAR.n1, name="ETMXsub", L=0.2, nr=nsilica)
    # SRC block
    model.connect(model.BSAR2.n3, model.SR3.n1, name="ls3", L=19.3661)
    model.connect(model.SR3.n2, model.SR2.n1, name="ls2", L=15.4435)
    model.connect(model.SR2.n2, model.SRM.n1, name="ls1", L=15.7586)
    model.connect(model.SRM.n2, model.SRMAR.n1, name="SRMsub", L=0.0749, nr=nsilica)
    # OMC block
    model.connect(model.SRMAR.n2, model.OMC_IC.n1, name="sSRM_OMC", L=0.2034+0.7278)
    model.connect(model.OMC_IC.n3, model.OMC_OC.n1, name="lIC_OC", L=0.2815)
    model.connect(model.OMC_OC.n2, model.OMC_CM1.n1, name="lOC_CM1", L=0.2842)
    model.connect(model.OMC_CM1.n2, model.OMC_CM2.n1, name="lCM1_CM2", L=0.2815)
    model.connect(model.OMC_CM2.n2, model.OMC_IC.n4, name="lCM2_IC", L=0.2842)

def add_cavities(model):
    # TODO: debugging -- only cavIMC and cavOMC give eigenmodes, all other
    #       cavities here yield None. In case of XARM (and probably the others
    #       too), the upper/lower variables in Cavity._update_eigenmode both
    #       have Im() = 0 -- something going wrong with computations here, or
    #       maybe have a typo or something in configuration parameters
    #model.add(Cavity("cavIMC", model.MC1.nodes.n3o, model.MC1.nodes.n4i))
    model.add(Cavity("cavXARM", model.ITMX.n2.o, model.ITMX.n2.i))
    #model.add(Cavity("cavYARM", model.ITMY.nodes.n2o, model.ITMY.nodes.n2i))
    #model.add(Cavity("cavSRX", model.SRM.nodes.n1o, model.SRM.nodes.n1i, model.ITMX.nodes.n1i))
    #model.add(Cavity("cavSRY", model.SRM.nodes.n1o, model.SRM.nodes.n1i, model.ITMY.nodes.n1i))
    #model.add(Cavity("cavPRX", model.PRM.nodes.n2o, model.PRM.nodes.n2i, model.ITMX.nodes.n1i))
    #model.add(Cavity("cavPRY", model.PRM.nodes.n2o, model.PRM.nodes.n2i, model.ITMY.nodes.n1i))
    #model.add(Cavity("cavOMC", model.OMC_IC.nodes.n3o, model.OMC_IC.nodes.n4i))

def make_aligo():
    ifo = Model()
    ifo.homs.append("00")
    ifo.add(define_components())
    setup_spaces(ifo)
    add_cavities(ifo)
    return ifo

aligo_ifo = make_aligo()
print(aligo_ifo.cavXARM.stability)
print(aligo_ifo.cavXARM.eigenmode)

# TODO: want to trace eigenmode of YARM down to PRM, uncomment following
#       once eigenmode computation problems above are sorted out
#trace_ETMY_PRM = aligo_ifo.beam_trace_path(
#    q_in=aligo_ifo.cavYARM.eigenmode,
#    from_node=aligo_ifo.ITMY.nodes.n1o,
#    to_node=aligo_ifo.PRM.nodes.n2i
#)[0]
#trace_ETMY_PRM.print()
#trace_ETMY_PRM.plot(show=True)

#def pykat_make_aligo():
#    base = aligo.make_kat()
#    bt = base.beamTrace(
#        base.cavYARM.trace_to_node(base.ITMY.nITMYs2)[0],
#        base.ITMY.nITMYs2,
#        base.PRM.nPRM2,
#        direction='x'
#    )
#    bt.print()
#
#pykat_make_aligo()
