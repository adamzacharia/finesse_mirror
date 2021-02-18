import pytest
import finesse
import numpy as np

def test_mirror_pitch_yaw_mode_content():
    """
    This reflects a perfectly aligned beam from a mirror.
    The beam has a waist at the mirror. The mirror is misaligned
    by a positive pitch/yaw. As we have right-handed coordinates
    for the components, this means the beam is deflected in a
    negative direction in x/y. Or this means that the 10/01 mode
    content has a negative sign.
    """
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1e15
    m m1 R=1 T=0 xbeta=1e-9 ybeta=1e-9
    s s2 l2.p1 m1.p2 L=1e15
    l l2 P=1

    gauss g1 m1.p1.o z=0 w0=1e-3
    modes maxtem=1
    
    ad u100 l1.p1.i 0 n=0 m=0
    ad u200 l2.p1.i 0 n=0 m=0
    ad u110 l1.p1.i 0 n=1 m=0
    ad u210 l2.p1.i 0 n=1 m=0
    ad u101 l1.p1.i 0 n=0 m=1
    ad u201 l2.p1.i 0 n=0 m=1 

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
    
    # right-handed rotation pitch yaw tilts beam in negative directions
    # after propagation 1e15m it should all be real valued, so a pure displacement
    assert(out['u110'] - (-a10) < 1e-15)
    assert(out['u101'] - (-a01) < 1e-15)
    # Yaw other side is same negative sign, but pitch is reversed
    # and beam goes up
    assert(out['u210'] - (-a10) < 1e-15)
    assert(out['u201'] - (+a01) < 1e-15)
    
    
def test_mirror_z_pitch_yaw_forces_side1():
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=0
    m m1 R=1 T=0
    s s2 l2.p1 m1.p2 L=0
    l l2 P=1

    gauss g1 m1.p1.o z=0 w0=1e-3
    modes maxtem=1
    free_mass m1_sus m1.mech mass=inf I_yaw=inf I_pitch=inf

    ad u100 m1.p1.i 0 n=0 m=0
    ad u200 m1.p2.i 0 n=0 m=0
    ad u110 m1.p1.i 0 n=1 m=0
    ad u210 m1.p2.i 0 n=1 m=0
    ad u101 m1.p1.i 0 n=0 m=1
    ad u201 m1.p2.i 0 n=0 m=1
    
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

    # negative here because mirror z direction is opposite to beams
    # so an increase in power applies a neative force
    Fz = -2 * IFO.l1.P / 299792458
    # positive beam x displacements should generate
    # a positive torque on the mirror from right-handed
    # rotation
    Fyaw = dx * 2 * IFO.l1.P / 299792458
    # a positive beam displacement in y should be negative...
    Fpitch = -dx * 2 * IFO.l1.P / 299792458

    assert(abs(out['Fz'] - Fz) < 1e-15)
    assert(abs(out['Fyaw'] - Fyaw) < 1e-15)
    assert(abs(out['Fpitch'] - Fpitch) < 1e-15)
    
    
def test_mirror_z_pitch_yaw_forces_side2():
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=0
    m m1 R=1 T=0
    s s2 l2.p1 m1.p2 L=0
    l l2 P=1

    gauss g1 m1.p1.o z=0 w0=1e-3
    modes maxtem=1
    free_mass m1_sus m1.mech mass=inf I_yaw=inf I_pitch=inf

    ad u100 m1.p1.i 0 n=0 m=0
    ad u200 m1.p2.i 0 n=0 m=0
    ad u110 m1.p1.i 0 n=1 m=0
    ad u210 m1.p2.i 0 n=1 m=0
    ad u101 m1.p1.i 0 n=0 m=1
    ad u201 m1.p2.i 0 n=0 m=1
    
    fsig {1/(2*np.pi)}

    ad Fz m1.mech.F_z &fsig.f
    ad Fyaw m1.mech.F_yaw &fsig.f
    ad Fpitch m1.mech.F_pitch &fsig.f

    sgen s l2.amp
    noxaxis
    """)
    IFO.l1.tem(1, 0, 1e-3, 0)
    IFO.l1.tem(0, 1, 1e-3, 0)

    q = finesse.BeamParam(w0=1e-3, z=0)

    out = IFO.run()

    dx  = out['u210'] * q.w0
    dy  = out['u201'] * q.w0

    Fz = 2 * IFO.l1.P / 299792458
    # positive beam x displacements should generate
    # a positive torque on the mirror from right-handed
    # rotation
    Fyaw = dx * 2 * IFO.l1.P / 299792458
    Fpitch = dx * 2 * IFO.l1.P / 299792458

    assert(abs(out['Fz'] - Fz) < 1e-15)
    assert(abs(out['Fyaw'] - Fyaw) < 1e-15)
    assert(abs(out['Fpitch'] - Fpitch) < 1e-15)
    
    
def test_mirror_drive_signal_mode_content():
    IFO = finesse.Model()

    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1e9
    m m1 R=1 T=0
    s s2 l2.p1 m1.p2 L=1e9
    l l2 P=1

    gauss g1 m1.p1.o z=0 w0=1e-3
    modes maxtem=1

    ad u100 l1.p1.i n=0 m=0 f=&fsig.f
    ad u200 l2.p1.i n=0 m=0 f=&fsig.f
    ad u110 l1.p1.i n=1 m=0 f=&fsig.f
    ad u210 l2.p1.i n=1 m=0 f=&fsig.f
    ad u101 l1.p1.i n=0 m=1 f=&fsig.f
    ad u201 l2.p1.i n=0 m=1 f=&fsig.f
    
    fsig 1

    sgen sz m1.mech.z
    sgen sy m1.mech.yaw
    sgen sp m1.mech.pitch
    noxaxis
    """)

    q = finesse.BeamParam(w0=1e-3, z=0)

    out = IFO.run()
    f0 = 299792458 / IFO.lambda0
    phi = np.exp(1j*2*np.pi/IFO.lambda0 * IFO.spaces.s1.L * IFO.fsig.f/f0)
    
    assert((out['u100']*phi).imag > 0)
    assert((out['u200']*phi).imag < 0)
    assert((out['u110']*phi).real < 0)
    assert((out['u210']*phi).real < 0)
    assert((out['u101']*phi).real < 0)
    assert((out['u201']*phi).real > 0)
    
def test_mirror_xybeta_curved_mirror():
    q = finesse.BeamParam(w0=1e-3, z=100)

    IFO = finesse.Model()
    IFO.parse(f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L={q.z}
    m m1 R=1 T=0 Rc={q.Rc} xbeta=1e-9 ybeta=1e-9

    gauss g1 l1.p1.o z=0 w0=1e-3
    modes maxtem=1

    ad u100 l1.p1.i n=0 m=0 f=0
    ad u110 l1.p1.i n=1 m=0 f=0
    ad u101 l1.p1.i n=0 m=1 f=0

    noxaxis
    """)

    out = IFO.run()

    q = finesse.BeamParam(w0=1e-3, z=0)

    out = IFO.run()

    dx  = out['u110'].real * q.w0
    dy  = out['u101'].real * q.w0
    
    # reflect beam from curved mirror some distance away.
    # back at the waist the beam should be displaced by the lever
    # arm and still tilted the same direction
    assert(abs(dx - IFO.m1.xbeta*-2*IFO.spaces.s1.L) < 1e-14)
    assert(abs(dy - IFO.m1.ybeta*-2*IFO.spaces.s1.L) < 1e-14)
    # accuracy on numerics here isn't as good
    assert(abs(out['u101'].imag * q.divergence - IFO.m1.ybeta) < 1e-9)
    assert(abs(out['u110'].imag * q.divergence - IFO.m1.xbeta) < 1e-9)