.. include:: /defs.hrst

.. _legacy_syntax:

=================
Finesse 2 support
=================

Supported legacy syntax
=======================

|Finesse| 3 supports most common |Finesse| 2 syntax via its legacy parsing mode. Legacy
parsing is available either via the :ref:`cli` (using :option:`kat3 run --legacy`) or in
Python using :meth:`.Model.parse_legacy` or :meth:`.Model.parse_legacy_file`.

The |Finesse| 2 syntax supported by the legacy parser is listed below. Directives not
listed below are not supported.

.. warning::

    Support for |Finesse| 2 script support is only provided as a convenience to assist
    in transitioning to |Finesse| 3. New scripts should always be written in |Finesse| 3
    script.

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
