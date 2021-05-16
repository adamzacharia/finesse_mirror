import pytest
import finesse


@pytest.mark.parametrize("R", (0.9, 0.999))
@pytest.mark.parametrize("f", (100e3, 1e6, 100e6))
@pytest.mark.parametrize("fsig", (1e-12, 1, 10000))
@pytest.mark.parametrize("phase", (0, 33.4123, 90))
def test_rf_readout_vs_pd2_cavity_length(R, f, fsig, phase):
    """Tests that RF Redaout generates the same signal as a pd2 rf + fsig demodulation
    for a cavity length change."""
    model = finesse.Model()
    model.parse(
        f"""
    l l1
    mod mod1 f={f} midx=0.1 order=1 mod_type=pm
    m m1 R={R} T={1-R}
    m m2 R=1 T=0
    link(l1, mod1, m1, 10, m2)

    readout_rf REFL9_X m1.p1.o f=&mod1.f phase={phase}
    ad REFL9_X_I_signal REFL9_X.I f=&fsig
    pd2 REFL9_X_I_signal_pd m1.p1.o f1=&mod1.f phase1=&REFL9_X.phase f2=&fsig

    fsig({fsig})
    sgen sig m2.mech.z

    xaxis(m2.phi, lin, -1m, 1m, 100)
    """
    )

    out3 = model.run()
    pd2 = out3["REFL9_X_I_signal_pd"]
    rout = out3["REFL9_X_I_signal"]
    # this tends to zero error if steps -> inf
    assert max(abs(rout - pd2) / abs(rout)) < 1e-12


@pytest.mark.parametrize("R", (0.9, 0.999))
@pytest.mark.parametrize("f", (100e3, 1e6, 100e6))
@pytest.mark.parametrize("phase", (0, 33.4123, 90))
def test_rf_readout_vs_pd2_cavity_length_freq_sweep(R, f, phase):
    model = finesse.Model()
    model.parse(
        f"""
    l l1
    mod mod1 f={f} midx=0.1 order=1 mod_type=pm
    m m1 R={R} T={1-R}
    m m2 R=1 T=0
    link(l1, mod1, m1, 10, m2)

    readout_rf REFL9_X m1.p1.o f=&mod1.f phase={phase}
    ad REFL9_X_I_signal REFL9_X.I f=&fsig
    pd2 REFL9_X_I_signal_pd m1.p1.o f1=&mod1.f phase1=&REFL9_X.phase f2=&fsig

    fsig(1)
    sgen sig m2.mech.z

    xaxis(fsig, log, 1e-10, 1M, 100)
    """
    )

    out3 = model.run()
    assert (
        max(
            abs(out3["REFL9_X_I_signal_pd"] - out3["REFL9_X_I_signal"])
            / abs(out3["REFL9_X_I_signal_pd"])
        )
        < 1e-12
    )
