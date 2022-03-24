import finesse
from finesse.analysis.actions import (
    Action,
    RunLocks,
    Series,
    Temporary,
    Change,
    Noxaxis,
)
from finesse.analysis.actions import (
    SensingMatrixDC,
    Minimize,
    Maximize,
    TemporaryParameters,
    OptimiseRFReadoutPhaseDC,
)

from finesse.knm import Map
from finesse.utilities.maps import circular_aperture

import matplotlib.pyplot as plt
import numpy as np


def make_virgo(
    display_plots=False,
    maxtem="off",
    thermal_state="warm",
    use_3f_error_signals=False,
    with_apertures=False,
    verbose=False,
    x_scale=1,
    zero_k00=False,
):
    # build the model from the common Virgo file
    # TODO: determine how to include this file without copying it to reduce maintanence.
    base = finesse.Model()
    base.parse(common_virgo_file)

    # Parsing exra code with DOF and readout definitions
    base.parse(
        """
    #kat

    # Useful lengths
    ###########################################################################
    var lpr (&lPR_POP.L + &sPOPsub.L * &sPOPsub.nr + &lPOP_BS.L)
    var lsrbs (&lsr.L + &sBSsub2.L * &sBSsub2.nr)
    var ln (&sBSsub1.L * &sBSsub1.nr + &lBS_CPN.L + &sCPNsub.L * &sCPNsub.nr + &sCPN_NI.L + &sNIsub.L * &sNIsub.nr)
    var lw (                           &lBS_CPW.L + &sCPWsub.L * &sCPWsub.nr + &sCPW_WI.L + &sWIsub.L * &sWIsub.nr)
    var lMI (0.5 * (&ln + &lw))
    var lPRC (&lpr + &lMI)
    var lSRC (&lsrbs + &lMI)
    var lSchnupp (&ln - &lw)


    # Useful frequencies
    ###########################################################################
    var fsrN (0.5 * c0 / &LN.L)
    var fsrW (0.5 * c0 / &LW.L)
    var fsrPRC (0.5 * c0 / &lPRC)
    var fsrSRC (0.5 * c0 / &lSRC)
    var f1_arm (125.5 * &fsrN - 300.0)  # Definition of f1, TDR section 2.3
    var f1_SRC (3.5 * &fsrN)
    var f1_PRC (3.5 * &fsrN)

    # DOFs
    ###########################################################################
    dof DARM NE.dofs.z -1 WE.dofs.z +1
    dof CARM NE.dofs.z +1 WE.dofs.z +1
    dof MICH NI.dofs.z -1 NE.dofs.z -1 WI.dofs.z +1 WE.dofs.z +1
    dof PRCL PR.dofs.z +1
    dof SRCL SR.dofs.z -1

    dof NARM NI.dofs.z +1 NE.dofs.z +1
    dof WARM WI.dofs.z +1 WE.dofs.z +1

    dof NI_z NI.dofs.z +1
    dof NE_z NE.dofs.z +1
    dof WI_z WI.dofs.z +1
    dof WE_z WE.dofs.z +1

    # Detectors
    ###########################################################################
    readout_dc B1 OMC1_2.p3.o
    readout_dc B2 B2_attenuator.p3.o
    readout_dc B4 B4_attenuator.p3.o
    readout_dc B7 NEAR.p2.o
    readout_dc B8 WEAR.p2.o

    ad CAR_AMP_PRin PRAR.p1.i f=0
    ad CAR_AMP_N NE.p1.o f=0
    ad CAR_AMP_W WE.p1.o f=0
    ad CAR_AMP_BS BS.p1.i f=0
    ad CAR_AMP_AS B1.p1.i f=0
    """
    )

    # setting phase config to not zero K00 phase, see 'phase' command in Finesse 2
    base._settings.phase_config.zero_k00 = zero_k00

    # set x_scale to (maybe) reduce numerical noise from radiation pressure
    base._settings.x_scale = x_scale

    # Set higher order modes, use base.modes('off') for plane-waves model
    # base.modes(maxtem=2)
    if maxtem == "off":
        base.modes("off")
    else:
        base.modes(maxtem=maxtem)

    # Any other change we want to do to the base model could go here
    # base.NE.Rcx = 1695.0 +10 # mismatched curvature

    # By default, surfaces are infinite. Using apertures will limit their size.
    if with_apertures:
        use_apertures(base)

    # Setting to adjust the RoCs and focal points as defined in the thermal state. Current options are 'warm' and 'cold'.
    set_thermal_state(base, thermal_state)

    # Displays the parameter values according to the thermal state
    if verbose:
        print_thermal_values(base)

    ## Recycling cavity lengths
    #
    # The recycling cavities (PRC, SRC) are designed such that their length and the RF modulation freqeuncies match in a specific way. We adjust the PRC/SRC lengths to match those conditions by changing the lengths of spaces. We often know the modulation frequency from the experiment precisely (can be readout from the signalgenerator), whereas the distances between the mirrors are more difficult to know with the same precision.

    ifo = base.deepcopy()

    adjust_PRC_length(ifo)
    adjust_SRC_length(ifo)

    if verbose:
        print_length(ifo)
        print_tunings(ifo)

    ## Pretuning
    #
    # Next, we bring the model to a sensible configuration by "pretuning", which uses the power of the carrier (main laser beam without RF modulation) to set the desired resonance conditions.
    #
    # This is done using following steps:
    #
    # 1. Switch off the modulators -> only use main carrier field in the following steps
    # 2. remove the SR and PR mirrors -> this removed any cross-coupling between the two arms, so we can tune them independently from each other
    # 3. Move the arm cavity end mirrors to maximise power in each arm -> arm cavities are on resonance
    # 4. Move the arm cavities to minimise power at the output -> interferometer is at the dark fringe
    # 5. Restore the PR mirror, and move it to maximise power in the PRC -> PRC is on resonance
    # 6. Restore the SR mirror, and move it to maximise power in the SRC -> SRC is on resonance
    # 7. Offset SR by 90° to place the interferometer on a dark fringe -> SRC is in the condition for Resonant Sideband Extraction (RSE)
    # 8. Restore the modulators -> for future tasks we require the RF modulation sidebands

    ifo.run(
        TemporaryParameters(
            Series(
                # Switch off the modulators and remove SR and PR by misaligning them
                Change(
                    {
                        "eom6.midx": 0,
                        "eom8.midx": 0,
                        "eom56.midx": 0,
                        "SR.misaligned": True,
                        "PR.misaligned": True,
                        "SRAR.misaligned": True,
                        "PRAR.misaligned": True,
                    }
                ),
                # Maximise arm power
                Maximize("B7_DC", "NE_z.DC", bounds=[-180, 180], tol=1e-14),
                Maximize("B8_DC", "WE_z.DC", bounds=[-180, 180], tol=1e-14),
                # Minimise dark fringe power
                Minimize("B1_DC", "MICH.DC", bounds=[-180, 180], tol=1e-14),
                # Bring in PR
                Change({"PR.misaligned": False}),
                # Maximise PRC power
                Maximize("CAR_AMP_BS", "PRCL.DC", bounds=[-180, 180], tol=1e-14),
                # Bring in SR
                Change({"SR.misaligned": False}),
                # Maximise SRC power, then offset by 90°
                Change({"SRCL.DC": 0}),
                Maximize("B1_DC", "SRCL.DC", bounds=[-180, 180], tol=1e-14),
                Change({"SRCL.DC": -90}, relative=True),
            ),
            exclude=(
                "PR.phi",
                "NI.phi",
                "NE.phi",
                "WI.phi",
                "WE.phi",
                "SR.phi",
                "NE_z.DC",
                "WE_z.DC",
                "MICH.DC",
                "PRCL.DC",
                "SRCL.DC",
            ),
        )
    )

    ifo.NE_z.DC = round(ifo.NE_z.DC.value, 4)
    ifo.WE_z.DC = round(ifo.WE_z.DC.value, 4)
    ifo.MICH.DC = round(ifo.MICH.DC.value, 4)
    ifo.PRCL.DC = round(ifo.PRCL.DC.value, 4)
    ifo.SRCL.DC = round(ifo.SRCL.DC.value, 3)

    ## DC offset
    #
    # From here on we have some options: the default operating condition is using a so-called DC lock for the main degree of freedom (DARM), which requires setting a DC offset to that DOF.
    #
    # However, the interferometer can be locked easier with an RF signal detected before the OMC. This can be used for special tests or before switching to the DC lock.
    #
    # The following code sets the DC offset so that the carrier light leaking out at the dark port (measured on the B1 diode) is 4mW. It's useful to now and then check the sensitivity, to make sure the pre-tuning worked.

    kat = ifo.deepcopy()
    kat.run(
        Series(
            # Switch off the modulators for pretuning
            TemporaryParameters(
                Series(
                    Change({"eom6.midx": 0, "eom8.midx": 0, "eom56.midx": 0}),
                    # Find the exact dark fringe, then search only for the negative solution
                    Minimize("B1_DC", "DARM.DC", tol=1e-10),
                    Minimize(
                        "B1_DC",
                        "DARM.DC",
                        method=None,
                        bounds=[kat.DARM.DC - 90, kat.DARM.DC],
                        offset=4e-3,
                        tol=1e-14,
                    ),
                ),
                exclude=("NE_z.DC", "WE_z.DC", "DARM.DC"),
            )
        )
    )

    if display_plots:
        plot_QNLS(kat, axis=[5, 500, 100])

    if verbose:
        print_powers(kat)

    # We can also check each DOF against the power at the relevant detector to check that they're all at maxima / minima:

    ## Length sensing and control signal
    #
    # The pre-tuning using the carrier power alone is a good start but typically not sufficient to set the interferometer operating point. Instead, we need to use the length-sensing and control (LSC) signals that are used in the experiment to control the mirror position. This ensures that we also correctly model the effects that are induced by the control loops, e.g., when a control loop mis-positions a mirror due an optical defect.
    #
    # Note: We often use the control signals also when we don't need to model the effects of the LSC system. From experience we know using the readouts from the experiment works well for automatically adjusting the operating point in the simulation.
    #
    # We will do the following steps:
    #  1. add the readouts that are being used to generting the error signals for the LSC system
    #  2. define which readout is used for which degree of freedom (DOF)
    #  3. optimise the demodulation phases for each RF readout
    #  4. compute the DC optical gains for each control transfer function
    #  5. use the information from the previous steps to add `lock` commands
    #  6. run the model once with the `lock` commands, which bring the interferometer more accurately into the operating point

    kat1 = kat.deepcopy()

    # Readouts with default demodulation phases (0), we will optimise those below
    kat1.parse(
        """
    #kat
    readout_rf B1p_56 SRAR.p2.o f=&eom56.f phase=0 output_detectors=True
    readout_rf B2_6 B2.p1.i f=&eom6.f phase=0 output_detectors=True
    readout_rf B2_56 B2.p1.i f=&eom56.f phase=0 output_detectors=True
    readout_rf B2_8 B2.p1.i f=&eom8.f phase=0 output_detectors=True

    # 3f readouts
    readout_rf B2_56_3f B2.p1.i f=3*&eom56.f phase=0 output_detectors=True
    readout_rf B2_6_3f B2.p1.i f=3*&eom6.f phase=0 output_detectors=True
    """
    )

    # Define a control scheme to link DoFs to readouts
    # Should be a list of tuples as (dof, readout, port)
    control_scheme = [
        ("PRCL", "B2_8", "I"),
        ("MICH", "B2_56", "I"),
        ("CARM", "B2_6", "I"),
        ("DARM", "B1p_56", "I"),
        ("SRCL", "B2_56", "Q"),
    ]

    # If using 3f error signals, we need to increase the order of modulation in addition to the control scheme for the central interferometer.
    if use_3f_error_signals:
        kat1.eom6.order = 3
        kat1.eom8.order = 3
        kat1.eom56.order = 3

        control_scheme = [
            ("PRCL", "B2_6_3f", "I"),
            ("MICH", "B2_56_3f", "I"),
            ("CARM", "B2_6", "I"),
            ("DARM", "B1p_56", "I"),
            ("SRCL", "B2_56_3f", "Q"),
        ]

    # extract individual dof/readout arrays for later use
    dofs = [x[0] for x in control_scheme]
    readouts = [x[1] for x in control_scheme]

    # Optimize the demodulation phases.
    # Ignore SRCL since its demodulation phase can be inferred from MICH.
    kat1.run(
        OptimiseRFReadoutPhaseDC(
            *[i for s in zip(dofs, readouts) for i in s if s[0] != "SRCL"], d_dof=1e-7
        )
    )

    # To cross check we can compute the sensing matrix, here using the DC gradient
    sensing_matrix = kat1.run(SensingMatrixDC(dofs, readouts, d_dof=1e-6))

    ## Locks
    #
    # We want to use the readouts in order to automatically tune the main mirrors to their operatin point. We use so-called `locks' for that.
    kat2 = kat1.deepcopy()

    # We can generate the locks from the control strategy using the sensing matrix.
    for dof, readout, port in control_scheme:
        # get the optical gain from the sensing matrix and calculate the lock gain
        optical_gain = sensing_matrix.out[dofs.index(dof), readouts.index(readout)]
        lock_gain = -1 / (optical_gain.real if port == "I" else optical_gain.imag)

        # Parse the locks
        # Handle DARM separately for now since we'll lock on both RF and DC.
        if dof != "DARM":
            kat2.parse(
                f"lock {dof}_lock {readout}.outputs.{port} {dof}.DC {lock_gain:10.5g} 1e-6"
            )
        else:
            kat2.parse(
                f"lock {dof}_rf_lock {readout}.outputs.{port} {dof}.DC {lock_gain:10.5g} 1e-6"
            )

            # lock DARM to 4mW
            # TODO: incorporate this into the control scheme somehow
            kat2.parse(
                f"lock {dof}_dc_lock B1.outputs.DC {dof}.DC {lock_gain:10.5g} 1e-6 offset=4m disabled=true"
            )

    # Run the locks to bring everything into place
    kat2.run(
        RunLocks(
            method="newton",
            display_progress=False,
            exception_on_fail=False,
            max_iterations=1000,
        )
    )

    # So far we used the RF readout from detector `B1p` for the `DARM` degree of freedom. In science mode the interferometer is switched to a DC readout using `B1`. We can switch also after tuning with `B1p` as shown below.
    kat3 = kat2.deepcopy()

    kat3.DARM.DC = 0.1
    kat3.run(DARM_RF_to_DC())

    if display_plots:
        plot_QNLS(kat, axis=[5, 500, 100])

    ## Using the Tuned Model
    #
    # Now that the model is tuned, we can simply return it.
    return kat3


def set_thermal_state(model, state="cold"):
    """Sets parameter values dependent upon if the ifo is warm or cold.

    TODO: Source for values?
    """

    if state == "warm":
        model.PR.Rc = -1430
        model.SR.Rc = 1430
        model.f_CPN_TL.value = -338008.0
        model.f_CPW_TL.value = -353134.0
    elif state == "cold":
        model.PR.Rc = -1477
        model.SR.Rc = 1443
        model.f_CPN_TL.value = float("inf")
        model.f_CPW_TL.value = float("inf")


def print_thermal_values(ifo):
    print(
        f"""
┌───────────────────────────┐
│ Parameter     Value       │
├───────────────────────────┤
│ PR.Rcx     :  {ifo.PR.Rc[0]:<11.2f} │
│ PR.Rcy     :  {ifo.PR.Rc[1]:<11.2f} │
│ SR.Rcx     :  {ifo.SR.Rc[0]:<11.2f} │
│ SR.Rcy     :  {ifo.SR.Rc[1]:<11.2f} │
│ f_CPN_TL   :  {ifo.f_CPN_TL.value.value:<11.2f} │
│ f_CPW_TL   :  {ifo.f_CPW_TL.value.value:<11.2f} │
└───────────────────────────┘"""
    )


def get_QNLS(model, axis=[5, 5000, 100]):
    kat = model.deepcopy()
    kat.parse(
        """
    #kat
    # Differentially modulate the arm lengths
    fsig(1)
    sgen darmx LN.h
    sgen darmy LW.h phase=180

    # Output the full quantum noise limited sensitivity
    qnoised NSR_with_RP B1.p1.i nsr=True
    # Output just the shot noise limited sensitivity
    qshot NSR_without_RP B1.p1.i nsr=True
    """
    )

    return kat.run(f'xaxis(darmx.f, "log", {axis[0]}, {axis[1]}, {axis[2]})')


def plot_QNLS(model, axis=[5, 5000, 400]):
    out = get_QNLS(model, axis)
    out.plot(["NSR_with_RP", "NSR_without_RP"], log=True, separate=False)
    return out


def adjust_PRC_length(model, verbose=False):
    """Adjust PRC length so that it fulfils the requirement.

    lPRC = 0.5 * c / (2 * f6), see TDR 2.3
    """
    from finesse.symbols import CONSTANTS

    # f6 = model.f6.value
    f6 = model.eom6.f.value  # works also for legacy
    if verbose:
        print("-- adjusting PRC length")
    ltmp = 0.5 * CONSTANTS["c0"] / (2 * f6)
    delta_l = ltmp.eval() - model.lPRC.value.eval()
    if verbose:
        print("   adusting lPOP_BS.L by {:.4g}m".format(delta_l))
    model.elements["lPOP_BS"].L += delta_l


def adjust_SRC_length(model, verbose=False):
    """Adjust SRC length so that it fulfils the requirement.

    lSRC = 0.5 * c / (2 * f6), see TDR 2.3
    """
    from finesse.symbols import CONSTANTS

    # f6 = model.f6.value
    f6 = model.eom6.f.value  # works also for legacy
    if verbose:
        print("-- adjusting SRC length")
    ltmp = 0.5 * CONSTANTS["c0"] / (2 * f6)
    delta_l = ltmp.eval() - model.lSRC.value.eval()
    if verbose:
        print("   adusting kat.lsr.L by {:.4g}m".format(delta_l))
    model.elements["lsr"].L += delta_l


def print_length(ifo):
    f6 = float(ifo.eom6.f.value)
    f8 = float(ifo.eom8.f.value)
    f56 = float(ifo.eom56.f.value)
    print(
        f"""
┌─────────────────────────────────────────────────┐
│- Arm lengths [m]:                               │
│  LN   = {ifo.elements["LN"].L.value:<11.4f} LW = {ifo.elements["LW"].L.value:<11.4f}            │
├─────────────────────────────────────────────────┤
│- Michelson and recycling lengths [m]:           │
│  ln   = {float(ifo.ln.value):<11.4f} lw       = {float(ifo.lw.value):<11.4f}      │
│  lpr  = {float(ifo.lpr.value):<11.4f} lsr      = {float(ifo.lsrbs.value):<11.4f}      │
│  lMI  = {float(ifo.lMI.value):<11.4f} lSchnupp = {float(ifo.lSchnupp.value):<11.4f}      │
│  lPRC = {float(ifo.lPRC.value):<11.4f} lSRC     = {float(ifo.lSRC.value):<11.4f}      │
├─────────────────────────────────────────────────┤
│- Associated cavity frequencies [Hz]:            │
│  fsrN   = {float(ifo.fsrN.value):<11.2f} fsrW   = {float(ifo.fsrW.value):<11.2f}      │
│  fsrPRC = {float(ifo.fsrPRC.value):<11.2f} fsrSRC = {float(ifo.fsrSRC.value):<11.2f}      │
│                                                 │
│- Modulation sideband frequencies [MHz]:         │
│  f6     = {f6/1e6:<12.6f} f8     = {f8/1e6:<12.6f}    │
│  f56     = {f56/1e6:<12.6f}                         │
├─────────────────────────────────────────────────┤
│- Check frequency match [MHz]:                   │
│  125.5*fsrN-300 = {(125.5*float(ifo.fsrN.value)-300)/1e6:<8.6f}                      │
│  0.5*fsrPRC     = {0.5*float(ifo.fsrPRC.value)/1e6:<8.6f}                      │
│  0.5*fsrSRC     = {0.5*float(ifo.fsrSRC.value)/1e6:<8.6f}                      │
│  9*f6           = {9*f6/1e6:<8.6f}                     │
└─────────────────────────────────────────────────┘
"""
    )


# TODO: these are incorrect, should be able to extract from model
def print_tunings(ifo):
    print(
        f"""
┌──────────────────┐
│ Optic     Tuning │
├──────────────────┤
│ PR  :  {ifo.PR.phi + ifo.PRCL.DC:9.4g} │
│ NI  :  {ifo.NI.phi - ifo.MICH.DC:9.4g} │
│ NE  :  {ifo.NE.phi + ifo.NE_z.DC - ifo.MICH.DC:9.4g} │
│ WI  :  {ifo.WI.phi + ifo.MICH.DC:9.4g} │
│ WE  :  {ifo.WE.phi + ifo.WE_z.DC + ifo.MICH.DC:9.4g} │
│ BS  :  {ifo.BS.phi.value:9.4g} │
│ SR  :  {ifo.SR.phi + ifo.SRCL.DC:9.4g} │
└──────────────────┘"""
    )


def print_powers(ifo):
    act = Series(
        Temporary(Change({"eom6.midx": 0, "eom8.midx": 0, "eom56.midx": 0}), Noxaxis())
    )
    out = ifo.run(act)
    # out = actions.temporary(noxaxis(ifo)
    print(
        """┌────────────────────────────────────────┐
│ Detector         Power [W]  Pow. ratio │
├────────────────────────────────────────┤"""
    )
    for detector in ifo.detectors:
        power = np.abs(out[detector]) ** 2
        if "CAR_AMP" in detector.name:
            print(f"│ {detector.name:12s}  :  {power:9.4g}  {power/ifo.i1.P:9.4g}  │")
    print("└────────────────────────────────────────┘")


def print_powers_tmp(state):
    out = state.previous_solution
    ifo = state.model
    print(
        """┌────────────────────────────────────────┐
│ Detector         Power [W]  Pow. ratio │
├────────────────────────────────────────┤"""
    )
    for detector in ifo.detectors:
        power = np.abs(out[detector]) ** 2
        if "CAR_AMP" in detector.name:
            print(f"│ {detector.name:12s}  :  {power:9.4g}  {power/ifo.i1.P:9.4g}  │")
    print("└────────────────────────────────────────┘")


def dof_plot(kat, dof, detector, axis=[-1, 1, 300], xscale=1, logy=True):
    axis = np.array(axis, dtype=np.float64)
    axis[:2] *= xscale
    out = kat.run(
        f'xaxis({dof}.DC, "lin", {axis[0]}, {axis[1]}, {axis[2]}, relative=True)'
    )
    try:
        out.plot([detector], logy=logy, degrees=False)
    except AttributeError:
        # Workaround for `out.plot` not currently working for readouts
        plt.figure()
        if logy:
            plt.semilogy(out.x[0], np.abs(out[detector]), label=detector)
        else:
            plt.plot(out.x[0], np.abs(out[detector]), label=detector)
        plt.xlabel(dof.name + " DC")
        plt.ylabel("A.U.")
        plt.show()
    return out


class DARM_RF_to_DC(Action):
    """Locks a model using DARM RF readout then transitions the model into using a DC
    readout and locks.

    Parameters
    ----------
    dc_kick : float, optional
        Amount to kick lock away from zero tuning
    lock_gain : float, optional
        Gain for the DC lock
    """

    def __init__(self, name="DarmRF2DC"):
        super().__init__(name)
        self.__lock_rf = RunLocks("DARM_rf_lock", display_progress=False)
        self.__lock_dc = RunLocks("DARM_dc_lock", display_progress=False)

    def _do(self, state, dc_offset=0.5e-3, lock_gain=-0.01):
        assert not state.model.DARM_rf_lock.disabled
        assert state.model.DARM_dc_lock.disabled

        self.__lock_rf._do(state)
        state.model.DARM_rf_lock.disabled = True

        # kick lock away from zero tuning for DC lock to grab with
        state.model.DARM.DC += dc_offset

        # take a guess at the gain
        state.model.DARM_dc_lock.gain = lock_gain
        state.model.DARM_dc_lock.disabled = False
        self.__lock_dc._do(state)
        return None

    def _requests(self, model, memo, first=True):
        self.__lock_rf._requests(model, memo)
        self.__lock_dc._requests(model, memo)
        return memo


def create_aperture_map(diam):
    """Creates a circular aperture map with specified diameter.

    Parameters
    ----------
    diam : float
        Diameter of the aperture in meters.
    """

    radius = diam / 2
    x = y = np.linspace(-radius, radius, 100)

    return Map(
        x,
        y,
        amplitude=circular_aperture(x, y, radius, x_offset=0.0, y_offset=0.0),
    )


def apply_surface_map(model, surface, smap):
    """Applies the provided surface map to each optic.

    Parameters
    ----------
    model : Model
        Finesse model containing the surface.
    surface : str
        Name of the surface to apply the map to.
    smap : Map
        Surface map to apply.
    """
    s = model.elements.get(surface)
    s.surface_map = smap


def use_apertures(model, substrate=False):
    """Convenience function to use apertures. Creates surface maps for each major
    surface in Virgo. See TDR table 5.2.

    Parameters
    ----------
    model : Model
        Finesse Virgo model containing all surfaces.
    substrate : bool
        Option to use the coating diameter (False) or the substrate diameter (True).
    """

    # (surface name, coating diameter, substrate diameter) values in meters
    for s in [
        ("NI", 0.340, 0.350),
        ("NE", 0.340, 0.350),
        ("WI", 0.340, 0.350),
        ("WE", 0.340, 0.350),
        ("PR", 0.340, 0.350),
        ("SR", 0.340, 0.350),
        ("BS", 0.530, 0.550),
    ]:
        # select coating or substrate
        diameter = s[1 + int(substrate)]

        # create the aperture map
        smap = create_aperture_map(diam=diameter)

        # apply to relevant surface
        apply_surface_map(model, s[0], smap)


common_virgo_file = """
#--------------------------------------------------------------------------
# An Advanced Virgo Plus input file for Finesse 3

# modulation frequencies [TDR, tab 2.3, pp 24]
var f6 6270777   # 6 MHz,  fmod1 in TDR
var f8 4/3*&f6   # 8 MHz,  4 / 3 * f6, fmod3 in TDR
var f56 9*&f6     # 56 MHz, 9 * f6, fmod2 in TDR

var nsilica 1.44963
var Mloss 30u

var etalonNI 0  # NI etalon tuning
var etalonWI 0  # WI etalon tuning

# Laser and modulators
###########################################################################
# EOM parameters from https://logbook.virgo-gw.eu/virgo/?r=34898
# and https://logbook.virgo-gw.eu/virgo/?r=38123
# and https://logbook.virgo-gw.eu/virgo/?r=41551
laser i1 P=40.0
s s0 i1.p1 eom6.p1 L=1m
mod eom6 f=&f6 midx=0.22
s sEOM6 eom6.p2 eom8.p1 L=0.1
mod eom8 f=&f8 midx=0.15
s sEOM8 eom8.p2 eom56.p1 L=0.1
mod eom56 f=&f56 midx=0.25

# REFL, B2 readout
###########################################################################
s s1 eom56.p2 FI.p1 L=0.2
# Lossless faraday isolator to pick off B2-beam
dbs FI
s s2 FI.p3 PRAR.p1 L=0

# Beam splitter to obtain 18 mW of power on B2 (with 40W input)
s s3 FI.p4 B2_attenuator.p1 L=0
bs B2_attenuator R=0.99816 T=0.00184
# B2 readout is at B2_attenuator.p3

# PRC
###########################################################################

# Power recycling mirror. Measured thickness (ref?). The AR-surface is
# wedged, therefore the AR-reflectivity is set as a loss.
# PR Rc -1477, measured cold IFO PR RoC [VIR-0029A-15]
# PR Rc -1430, design value to have good matching (should correspond to
# warm compensated ifo), PRAR Rc -3.62, measured PR AR RoC [VIR-0029A-15].
# PR transmission and PR AR reflectivity 160u [VIR-0029A-15], here set as
# loss

m PRAR R=0.0 L=160u Rc=-3.62
s sPRsub PRAR.p2 PR.p1 L=0.1003 nr=&nsilica
m PR T=0.04835 L=30u Rc=-1430.0

# Space between PR and POP. Length from TDR.
s lPR_POP PR.p2 POP_AR.p1 L=0.06

# Pick off plate. The angle of incidence and the physical distance the beam
# propagates inside POP are computed from thickness of 3.5 cm [TDR], 6 deg
# tilt [TDR]. POP AR is wedged, thus one AR-reflectivity is set as a loss.
# POP reflectivities [VIR-0027A-15]

bs POP_AR R=0.0 L=125u alpha=6.0
s sPOPsub POP_AR.p3 POP.p1 L=0.03549 nr=&nsilica
bs POP R=184u L=0.0 alpha=4.135015
# B4' port is POP.p4, attenuated B4 is B4_attenuator.p3

s sB4_att POP.p4 B4_attenuator.p1
bs B4_attenuator R=0.7344 T=0.2656

# Space between POP and BS. Measured. Reference?
s lPOP_BS POP.p3 BS.p1 L=5.9399

# BS
###########################################################################
# Angles of incidence and the physical distance the beam propagates inside
# the BS substrate are computed using BS thickness of 6.5 cm, angle of
# incidence of 45 degrees, and refractive index of nsilica. All from TDR.
# BS transmission and BS AR relectivty [VIR-0446B-14]
# TODO get referece for 329u AR reflectivity

bs BS T=0.5012 L=30u alpha=-45.0
free_mass BS_sus BS.mech mass=34

s sBSsub1 BS.p3 BSAR1.p1 L=0.074459 nr=&nsilica
s sBSsub2 BS.p4 BSAR2.p1 L=0.074459 nr=&nsilica
bs BSAR1 R=329u L=30u alpha=-29.1951
bs BSAR2 R=329u L=30u alpha=-29.1951

# North arm
###########################################################################

# Distance between beam splitter and compensation plate. Measured. Ref?
s lBS_CPN BSAR1.p3 CPN1.p1 L=5.3662

# Compensation plate. Thickness from [TDR, tab 2.9], losses [VIR-0153A-16]
m CPN1 R=0.0 L=22u
s sCPNsub CPN1.p2 CPN2.p1 L=0.035 nr=&nsilica
m CPN2 R=0.0 L=44u

# Thermal lens in compensation plate
lens CPN_TL f=&f_CPN_TL
link(CPN2, CPN_TL)
s sCPN_NI CPN_TL.p2 NIAR.p1 L=0.2


# North input mirror. The AR-surface is not wedged, thus the AR-reflectivity
# is set as a reflectivity. NI and NIAR relectvity [IM04, VIR-0544A-14]
# NI Loss set to match measured roundtrip loss of 61 +- 5 ppm [Loggbook 38601]
# TODO get value for NIAR loss, or set a default
# Measured thickness. Ref?
# NI Rc -1424.6, measured cold IFO NI RoC [VIR-0544A-14]
# NIAR Rc -1420, design NI AR RoC [TDR, table 2.6]

m NIAR R=32u L=0.0 Rc=-1424.6 phi=&NI.phi+&etalonNI
s sNIsub NIAR.p2 NI.p1 L=0.20026 nr=&nsilica
m NI T=0.01377 L=27u Rc=-1424.6
#free_mass NI_sus NI.mech mass=42
pendulum NI_sus NI.mech mass=42 fz=0.76 Qz=20

# measured value (Jerome)
s LN NI.p2 NE.p1 L=2999.818

# North end mirror. The AR-surface is wedged, thus the AR-reflectivity is set
# as a loss. Thickness from TDR. NE Rc 1695, measured cold IFO. NE ROC,
# transmission, NEAR reflectivity [EM01, VIR-0269A-15]

m NE T=4.4u L=27u Rc=1695.0
s sNEsub NE.p2 NEAR.p1 L=0.2 nr=&nsilica
m NEAR R=0.0 L=133u
#free_mass NE_sus NE.mech mass=42
pendulum NE_sus NE.mech mass=42 fz=0.76 Qz=20


# Warm
###########################################################################

# BS to compensation plate. Measured. Ref?
s lBS_CPW BS.p2 CPW1.p1 L=5.244

# Compensation plate CP02. Thickness from [TDR, tab 2.9] surface
# reflectivities from [VIR-0506B-14]
m CPW1 R=0.0 L=87u
s sCPWsub CPW1.p2 CPW2.p1 L=0.035 nr=&nsilica
m CPW2 R=0.0 L=114u

# Thermal lens in compensation plate
lens CPW_TL f=&f_CPW_TL
link(CPW2, CPW_TL)
# Space between compensation plate and WI. From TDR.
s sCPW_WI CPW_TL.p2 WIAR.p1 L=0.2

# West input mirror. The AR-surface is not wedged, thus the AR-reflectivity
# is set as a reflectivity. WI reflectivities [IM02, VIR-0543A-14]. WI and
# WE loss set to match measured roundtrip loss of 56 +- 5 ppm [Loggbook 38601].
# WI Rc -1424.5, measured cold IFO WI RoC [IM02, VIR-0543A-14]
# WIAR Rc -1420, design WI AR RoC [TDR, table 2.6]

m WIAR R=58u L=0.0 Rc=-1424.5 phi=&WI.phi+&etalonWI
s sWIsub WIAR.p2 WI.p1 L=0.20031 nr=&nsilica
m WI T=0.01375 L=27u Rc=-1424.5
pendulum WI_sus WI.mech mass=42 fz=0.76 Qz=20
#free_mass WI_sus WI.mech mass=42

# measured value (Jerome)
s LW WI.p2 WE.p1 L=2999.788

# West end mirror. The AR-surface is wedged, thus the
# AR-reflectivity is set as a loss.
# WE reflectivities [EM03, VIR-0270A-15]
# WE Rc 1696, measured cold IFO WE RoC [VIR-0270A-15]

m WE T=4.3u L=27u Rc=1696.0
s sWEsub WE.p2 WEAR.p1 L=0.2 nr=&nsilica
m WEAR R=0.0 L=155u
pendulum WE_sus WE.mech mass=42 fz=0.76 Qz=20
#free_mass WE_sus WE.mech mass=42

# SRC
###########################################################################

# TODO get length reference
s lsr BSAR2.p3 SR.p1 L=5.943

# SR mirror, substrate length from VIR-0028A-15
# SR transmissimivity optimized for O4, see
# https://wiki.virgo-gw.eu/AdvancedVirgoPlus/Meeting190503
# SR Rc 1443, easured cold IFO SR RoC [VIR-0028A-15]
# using Rc 1430 to match the PRC (should correspond to warm compensated ifo)
# SRAR Rc 3.59, design [TDR, table 2.8]
# SR AR (surface 2) reflectivity [VIR-0028A-15]

m SR T=0.4 L=30u Rc=1430.0
s sSRsub SR.p2 SRAR.p1 L=0.1004 nr=&nsilica
m SRAR R=0.0 L=141u Rc=3.59

# OMCpath
###########################################################################

# All parameters in the block are from the TDR, table 7.16.

s sSR_MMTL SRAR.p2 MMT_L.p1 L=4.451
# Meniscus lens. Focal length obtained via lensmaker's equation with
# thin lens approximation, and assuming n = 1.44963.
lens MMT_L f=-3.596
s sMMT_ML_M1 MMT_L.p2 MMT_M1.p1 L=0.6
# Telescope mirror 1
bs MMT_M1 R=1.0 T=0.0 Rc=1.44
s sMMT_M1_M2 MMT_M1.p2 MMT_M2.p1 L=0.765
# Telescope mirror 2
bs MMT_M2 R=1.0 T=0.0 Rc=0.09
s sMMT_M2_L1 MMT_M2.p2 MMT_L1.p1 L=0.5

# Modematching lenses.
# -----------------------------------------------------------
# Focal length mnually adjusted for a match to OMC, should
# be replaced by proper beam path
lens MMT_L1 f=0.582
s sMMT_L1_L2 MMT_L1.p2 MMT_L2.p1 L=0.12
lens MMT_L2 f=-0.881


# OMC
###########################################################################
# The round trip loss measured in Cascina is 60ppm, this loss is insert in the trasmittivity of the OMC1_4,
# it contain both round trip loss, T_4 and T_3 real values (1.1 ppm and 1.3ppm).
# The other Ts are been calculated using the Finesse and considering the curved HR mirror (OMC1_3) as ideal,
# and equal Input/Output mirrors R,T and L.
# see https://tds.virgo-gw.eu/?content=3&r=18807}{VIR-0535A-21.
# ROCs and lengths are from https://tds.virgo-gw.eu/?content=3&r=18807}
# The OMC separation distance of 0.9 cm is from TDR page 254.

#handout https://git.ligo.org/virgo/isc/finesse/common_virgo_file/-/blob/master/handout/handout_main.tex

s sL2_OMC1 MMT_L2.p2 OMC1_1.p1 L=0.99

# OMC
# TODO: add OMC_f3 notebook
# handout http://www.gwoptics.org/finesse/reference/
bs OMC1_1 R=0.99715 T=0.00285 alpha=6
s sOMC1_1 OMC1_1.p3 OMC1_2.p1 L=0.0613 nr=&nsilica
bs OMC1_2 R=0.99715 T=0.00285 alpha=6
s sOMC1_2 OMC1_2.p2 OMC1_3.p1 L=0.0626 nr=&nsilica
bs OMC1_3 T=1.1u L=0.0 alpha=6 Rc=1.700
s sOMC1_3 OMC1_3.p2 OMC1_4.p1 L=0.0613 nr=&nsilica
bs OMC1_4 T=1.3u L=60u alpha=6
s sOMC1_4 OMC1_4.p2 OMC1_1.p4 L=0.0626 nr=&nsilica
cavity cavOMC1 OMC1_1.p3.o

# B1 output is OMC1_2.p3

# cavities
###########################################################################
# Arms
cav cavW WI.p2.o priority=3
cav cavN NI.p2.o priority=3
# PRC
cav cavPRW PR.p2.o via=WI.p1.i priority=2
cav cavPRN PR.p2.o via=NI.p1.i priority=2
#cav cavPRN NI.p1.o via PR.p2.i priority=2
# SRC
cav cavSRW SR.p1.o via=WI.p1.i priority=1
cav cavSRN SR.p1.o via=NI.p1.i priority=1


# Lenses
###########################################################################
# Compensation plate focal lengths for cold IFO. Values optimised to yield
# a well matched cold interferomter at 40 W with PRM and SRM HR RoCs of 1430m
var f_CPN_TL -338003     # North
var f_CPW_TL -353138     # West
"""
