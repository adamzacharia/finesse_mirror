.. include:: /defs.hrst

.. _noisy_scanning:

Scanning with a noisy laser
---------------------------

|Finesse| normally assumes the laser to be a perfect source, but in this example we show
how to scan over the laser frequency while injecting some amplitude and frequency noise.

To start, we define a simple cavity based on :ref:`simple_example`.

.. jupyter-execute::

    import matplotlib.pyplot as plt
    import numpy as np

    import finesse
    from finesse.analysis.actions import Xaxis, TupleSweep

    finesse.init_plotting()

    kat = finesse.Model()
    kat.parse(
        """
        modes(maxtem=3)
        # Add a Laser named L0 with a power of 1 W.
        l L0 P=1

        # Space attaching L0 <-> m1 with length of 0 m (default).
        s s0 L0.p1 m1.p1

        # Input mirror of cavity.
        m m1 R=0.99 T=0.01 Rc=-0.7

        # Intra-cavity space with length of 1 m.
        s CAV m1.p2 m2.p1 L=1

        # End mirror of cavity.
        m m2 R=0.991 T=0.009 Rc=0.7 xbeta=0.00005

        # Power detector on transmission
        pd trns m2.p2.o

        # Declare cavity and setup a cavity property detector
        cav cavity m1.p2.o
        cp cp_FSR cavity prop=fsr
        """
    )

Firstly, we will do a normal frequency scan, using
:class:`.finesse.analysis.actions.axes.Xaxis`:

.. jupyter-execute::

    # Use the FSR property of the cavity to setup the range of the scan
    start_scan = -0.1 * kat.cavity.FSR
    end_scan = 1.1 * kat.cavity.FSR
    N = 4000  # Number of points for the scan

    perfect_scan = kat.run(Xaxis(kat.L0.f, "lin", start_scan, end_scan, N))
    perfect_scan.plot("trns", logy=True);

The previous scan assumes a perfect laser. Let's redo the analysis but with a laser with
a frequency and amplitude noise.

We start by generating two noisy arrays for the laser power and frequency, by adding
some normally distributed random noise.

.. jupyter-execute::

    noisy_power = kat.L0.P + np.random.normal(scale=0.1, size=N)
    noisy_f = np.linspace(start_scan, end_scan, N) + np.random.normal(
        scale=500_000, size=N)

    plt.plot(np.arange(N), noisy_power);
    plt.xlabel("Scan step")
    plt.ylabel("Power [w]")
    plt.title("Noisy power distribution")
    plt.show()
    plt.plot(np.arange(N), noisy_f);
    plt.xlabel("Scan step")
    plt.ylabel("Frequency [hz]")
    plt.title("Noisy linear frequency ramp")
    plt.show();

Then, we use the :class:`.finesse.analysis.actions.series.TupleSweep` action to run a
sweep where we modify a tuple of parameters at every step of the sweep. This is a
modified :class:`.finesse.analysis.actions.series.For` action that executes a
:class:`.finesse.analysis.actions.axes.Noxaxis` at every step.

.. note::

    You could achieve similar results by creating a
    :class:`.finesse.components.Variable`, and setting the laser frequency and amplitude
    to that variable with the appropriate scaling and sweeping over the variable.

.. warning::

    The :class:`.finesse.analysis.actions.series.TupleSweep` action is currently not as
    performant as a normal Xaxis.

.. jupyter-execute::

    noisy_scan = kat.run(TupleSweep((kat.L0.P, kat.L0.f), (noisy_power, noisy_f)))

    plt.figure()
    plt.title("Comparison between a scan without and with noise")
    plt.plot(
        np.linspace(start_scan, end_scan, N),
        np.array(noisy_scan["trns"]),
        label="scan with laser noise",
    )
    plt.plot(perfect_scan.x[0], perfect_scan['trns'], label="scan without noise")
    plt.yscale("log")
    plt.xlabel("L0.f [Hz]")
    plt.ylabel("Power [W]")
    plt.legend()
    plt.show()

:jupyter-download-script:`Click to download example as python script <frequency_dependant_squeezing>`

:jupyter-download-nb:`Click to download example as Jupyter notebook <frequency_dependant_squeezing>`
