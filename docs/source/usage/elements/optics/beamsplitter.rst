Beamsplitter
~~~~~~~~~~~~

.. kat:element:: beam_splitter


Parameters
**********

Listed below are the parameters of the beamsplitter component. Certain parameters can be changed
during a simulation and some cannot, which is highlighted in the `can change during simulation`
column. These changeable parameters can be used by actions such as ``xaxis`` or ``change``.
Those that cannot must be changed before a simulation is run.

.. jupyter-execute::
    :hide-code:

    import finesse
    finesse.utilities.misc.doc_element_parameter_table(finesse.components.Beamsplitter)
