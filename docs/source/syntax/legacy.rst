.. include:: /defs.hrst

.. _legacy_syntax:

============================
Supported |Finesse| 2 syntax
============================

|Finesse| 3 supports most common |Finesse| 2 syntax via its :ref:`legacy parsing mode
<legacy_mode>`. This page lists the supported syntax. Assume that any command not listed on this
page is not currently supported.

.. note::

    Support for |Finesse| 2 script support is only provided as a convenience to assist in
    transitioning to |Finesse| 3. New scripts should always be written in |Finesse| 3 script.

.. todo::

    Finish documenting supported legacy kat syntax.

Components
----------

:laser:

    Laser (input light).

    :Parameters:

        **P**

            Light power in watts.

        **f**

            Frequency offset to the default frequency.

        **phase**

            Phase offset in degrees.

:mirror:

:beam_splitter:

:directional_beam_splitter:

:isolator:

:modulator:

:lens:

Detectors
---------

:amplitude_detector:

:beam_detector:

:beam_property_detector:

:power_detector:

:quantum_noise_detector:
