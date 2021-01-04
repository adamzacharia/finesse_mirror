import pytest
import finesse
import numpy as np
from numpy.testing import assert_allclose

@pytest.fixture
def model():    
    kat = finesse.Model()
    kat.parse_legacy("""
    l i1 1 0 0 nlaser
    s sin 0 nlaser nBS1

    bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nAS
    s sX 0 1 nBS3 nX
    s sY 0 1 nBS2 nY

    m mX 1 0 0 nX dump
    m mY 1 0 0 nY dump

    pd PIN nlaser*
    pd PREFL nlaser
    pd PAS nAS

    xaxis BS phi lin 0 1000 10
    yaxis lin abs:deg

    maxtem off
    """)
    return kat
    
def test_vacuum_normal(model):
    out = model.run()
    assert_allclose(out['PREFL'] + out['PAS'], out['PIN'], rtol=1e-14, atol=1e-14)
    
def test_vacuum_AoI(model):
    model.BS.alpha = 45
    out = model.run()
    assert_allclose(out['PREFL'] + out['PAS'], out['PIN'], rtol=1e-14, atol=1e-14)
    
def test_glass_AoI(model):
    model.BS.alpha = 45
    model.spaces.sX.nr = 1.45
    model.spaces.sY.nr = 1.45
    out = model.run()
    assert_allclose(out['PREFL'] + out['PAS'], out['PIN'], rtol=1e-14, atol=1e-14)