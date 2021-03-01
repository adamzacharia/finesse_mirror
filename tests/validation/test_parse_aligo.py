import finesse


def test_parse():
    model = finesse.Model()

    model.parse(
        """
    # modulators for core interferometer sensing - Advanced LIGO, CQG, 2015
    # http://iopscience.iop.org/article/10.1088/0264-9381/32/7/074001/meta#cqg507871s4-8
    # 9MHz (CARM, PRC, SRC loops)
    variable f1 9099471
    variable f2 45497355
    variable nsilica 1.45
    variable Mloss 30u
    variable Larm 3994


    ###   laser
    ###########################################################################
    # Laser and input optics
    laser L0 P=125

    mod mod1 f=&f1 midx=0.18 order=1 mod_type=pm
    # 45MHz (MICH, SRC loops)
    mod mod2 f=&f2 midx=0.18 order=1 mod_type=pm

    link(L0, mod1, mod2)
    ###########################################################################


    ###   PRC
    ###########################################################################
    s sPRCin mod2.p2 PRMAR.p1
    m PRMAR R=0 L=40u xbeta=&PRM.xbeta ybeta=&PRM.ybeta phi=&PRM.phi
    s sPRMsub1 PRMAR.p2 PRM.p1 L=0.0737 nr=&nsilica
    m PRM T=0.03 L=8.5u Rc=11.009
    s lp1 PRM.p2 PR2.p1 L=16.6107
    bs PR2 T=250u L=&Mloss alpha=-0.79 Rc=-4.545
    s lp2 PR2.p2 PR3.p1 L=16.1647
    bs PR3 T=0 L=&Mloss alpha=0.615 Rc=36.027
    s lp3 PR3.p2 BS.p1 L=19.5381
    ###########################################################################


    ###   BS
    ###########################################################################
    bs BS R=0.5 L=&Mloss alpha=45
    s BSsub1 BS.p3 BSAR1.p1 L=0.0687 nr=&nsilica
    s BSsub2 BS.p4 BSAR2.p2 L=0.0687 nr=&nsilica
    bs BSAR1 L=50u R=0 alpha=-29.195
    bs BSAR2 L=50u R=0 alpha=29.195
    ###########################################################################


    ###   Yarm
    ###########################################################################
    # Distance from beam splitter to Y arm input mirror
    s ly1 BS.p2 ITMYAR.p1 L=5.0126

    # Y arm input mirror
    m ITMYAR R=0 L=20u xbeta=&ITMY.xbeta ybeta=&ITMY.ybeta phi=&ITMY.phi
    s ITMYsub ITMYAR.p2 ITMY.p1 L=0.2 nr=&nsilica
    m ITMY T=0.014 L=&Mloss Rc=-1934

    s LY ITMY.p2 ETMY.p1 L=&Larm

    m ETMY T=5u L=&Mloss Rc=2245
    s ETMYsub ETMY.p2 ETMYAR.p1 L=0.2 nr=&nsilica
    m ETMYAR 0 500u xbeta=&ETMY.xbeta ybeta=&ETMY.ybeta phi=&ETMY.phi

    ###########################################################################


    ###   Xarm
    ###########################################################################
    # Distance from beam splitter to X arm input mirror
    s lx1 BSAR1.p3 ITMXAR.p1 L=4.993

    m ITMXAR R=0 L=20u xbeta=&ITMX.xbeta ybeta=&ITMX.ybeta phi=&ITMX.phi
    s ITMXsub ITMXAR.p2 ITMX.p1 L=0.2 nr=&nsilica
    m ITMX T=0.014 L=&Mloss Rc=-1934

    s LX ITMX.p2 ETMX.p1 L=&Larm

    m ETMX T=5u L=&Mloss Rc=2245
    s ETMXsub ETMX.p2 ETMXAR.p1 L=0.2 nr=&nsilica
    m ETMXAR 0 500u xbeta=&ETMX.xbeta ybeta=&ETMX.ybeta phi=&ETMX.phi
    ###########################################################################


    ###   SRC
    ###########################################################################
    s ls3 BSAR2.p4 SR3.p1 L=19.3661
    bs SR3 T=0 L=&Mloss alpha=0.785 Rc=35.972841
    s ls2 SR3.p2 SR2.p1 L=15.4435
    bs SR2 T=0 L=&Mloss alpha=-0.87 Rc=-6.406
    s ls1 SR2.p2 SRM.p1 L=15.7586
    m SRM T=0.20 L=8.7u Rc=-5.6938
    s SRMsub SRM.p2 SRMAR.p1 L=0.0749 nr=&nsilica
    m SRMAR R=0 L=50n
    ###########################################################################
    """
    )
