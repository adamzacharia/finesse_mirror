import pytest
import finesse
import numpy as np

def test_bs_pitch_yaw_mode_content():
    """
    This reflects a perfectly aligned beam from a bs.
    The beam has a waist at the bs. The bs is misaligned
    by a positive pitch/yaw. As we have right-handed coordinates
    for the components, this means the beam is deflected in a
    negative direction in x/y. Or this means that the 10/01 mode
    content has a negative sign.
    """
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1e15
    l l2 P=1
    s s2 l2.p1 m1.p2 L=1e15
    bs m1 R=1 T=0 xbeta=1e-9 ybeta=1e-9
    
    l l3 P=1
    s s3 l3.p1 m1.p3 L=1e15
    l l4 P=1
    s s4 l4.p1 m1.p4 L=1e15
    
    gauss g1 m1.p1.o z=0 w0=1e-3
    modes maxtem=1
    
    ad u100 l1.p1.i 0 n=0 m=0
    ad u110 l1.p1.i 0 n=1 m=0
    ad u101 l1.p1.i 0 n=0 m=1
    ad u200 l2.p1.i 0 n=0 m=0
    ad u210 l2.p1.i 0 n=1 m=0
    ad u201 l2.p1.i 0 n=0 m=1
    ad u300 l3.p1.i 0 n=0 m=0
    ad u310 l3.p1.i 0 n=1 m=0
    ad u301 l3.p1.i 0 n=0 m=1
    ad u400 l4.p1.i 0 n=0 m=0
    ad u410 l4.p1.i 0 n=1 m=0
    ad u401 l4.p1.i 0 n=0 m=1 

    noxaxis
    """)

    out = IFO.run()
    
    q = finesse.BeamParam(w0=1e-3, z=0)
    # factor of 2 because angle change is twice the misalignment
    a10 = 2 * IFO.m1.xbeta/q.divergence
    a01 = 2 * IFO.m1.ybeta/q.divergence

    # 00 power should be 1 - the power in ecah 10 01 mode
    assert(abs(abs(out['u100'])**2 - (1 - a10**2 - a01**2)) < 1e-15)
    assert(abs(abs(out['u200'])**2 - (1 - a10**2 - a01**2)) < 1e-15)
    assert(abs(abs(out['u300'])**2 - (1 - a10**2 - a01**2)) < 1e-15)
    assert(abs(abs(out['u400'])**2 - (1 - a10**2 - a01**2)) < 1e-15)
    
    # right-handed rotation pitch yaw tilts beam in negative directions
    # after propagation 1e15m it should all be real valued, so a pure displacement
    assert(abs(out['u110'] - (-a10)) < 1e-15)
    assert(abs(out['u101'] - (-a01)) < 1e-15)
    assert(abs(out['u210'] - (-a10)) < 1e-15)
    assert(abs(out['u201'] - (-a01)) < 1e-15)
    # Yaw other side is same negative sign, but pitch is reversed
    # and beam goes up
    assert(abs(out['u310'] - (-a10)) < 1e-15)
    assert(abs(out['u301'] - (+a01)) < 1e-15)
    assert(abs(out['u410'] - (-a10)) < 1e-15)
    assert(abs(out['u401'] - (+a01)) < 1e-15)
    

@pytest.mark.parametrize("port", ("m1.p1", "m1.p2", "m1.p3", "m1.p4"))
def test_z_pitch_yaw_forces_side1(port):
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 {port} L=0
    bs m1 R=1 T=0

    gauss g1 {port}.i z=0 w0=1e-3
    modes maxtem=1
    free_mass m1_sus m1.mech mass=inf I_yaw=inf I_pitch=inf

    ad u100 {port}.i 0 n=0 m=0
    ad u110 {port}.i 0 n=1 m=0
    ad u101 {port}.i 0 n=0 m=1
    
    fsig {1/(2*np.pi)}

    ad Fz m1.mech.F_z &fsig.f
    ad Fyaw m1.mech.F_yaw &fsig.f
    ad Fpitch m1.mech.F_pitch &fsig.f

    sgen s l1.amp
    noxaxis
    """)
    IFO.l1.tem(1, 0, 1e-3, 0)
    IFO.l1.tem(0, 1, 1e-3, 0)

    q = finesse.BeamParam(w0=1e-3, z=0)

    out = IFO.run()

    dx  = out['u110'] * q.w0
    dy  = out['u101'] * q.w0
    side = 1 if ("p1" in port) or ("p2" in port) else 2
    
    if side == 1:
        # negative here because mirror z direction is opposite to beams
        # so an increase in power applies a neative force
        Fz = -2 * IFO.l1.P / 299792458
        # positive beam x displacements should generate
        # a positive torque on the mirror from right-handed
        # rotation
        Fyaw = dx * 2 * IFO.l1.P / 299792458
        # a positive beam displacement in y should be negative...
        Fpitch = -dx * 2 * IFO.l1.P / 299792458
    else:
        # all opposite from side 2 except yaw
        Fz = 2 * IFO.l1.P / 299792458
        Fyaw = dx * 2 * IFO.l1.P / 299792458
        Fpitch = dx * 2 * IFO.l1.P / 299792458

    assert(abs(out['Fz'] - Fz) < 1e-15)
    assert(abs(out['Fyaw'] - Fyaw) < 1e-15)
    assert(abs(out['Fpitch'] - Fpitch) < 1e-15)