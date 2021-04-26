.. include:: /defs.hrst

======
Optics
======

Common optical building blocks are provided for building up an optical system.
Some have more detailed pages which are listed in the table of contents below.

.. toctree::
    :maxdepth: 2

    optics/mirror.rst
    optics/beamsplitter.rst

Directional Beamsplitter
************************

.. kat:element:: directional_beamsplitter


Isolator
********
.. kat:element:: isolator

Parameters
^^^^^^^^^^
.. jupyter-execute::
    :hide-code:

    import finesse
    finesse.utilities.misc.doc_element_parameter_table(finesse.components.Isolator)

Lens
****
.. kat:element:: lens

Parameters
^^^^^^^^^^
.. jupyter-execute::
    :hide-code:

    import finesse
    finesse.utilities.misc.doc_element_parameter_table(finesse.components.Lens)


Modulator
*********
.. kat:element:: modulator

Parameters
^^^^^^^^^^
.. jupyter-execute::
    :hide-code:

    import finesse
    finesse.utilities.misc.doc_element_parameter_table(finesse.components.Modulator)

Optical Bandpass
****************
.. kat:element:: optical_bandpass

Parameters
^^^^^^^^^^
.. jupyter-execute::
    :hide-code:

    import finesse
    finesse.utilities.misc.doc_element_parameter_table(finesse.components.OpticalBandpassFilter)