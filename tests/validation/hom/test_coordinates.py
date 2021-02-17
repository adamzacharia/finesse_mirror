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