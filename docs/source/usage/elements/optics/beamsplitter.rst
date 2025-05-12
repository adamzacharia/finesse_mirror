Beamsplitter
~~~~~~~~~~~~

.. kat:element:: beamsplitter

    RTL relationship
    ================

    See :ref:`rtl_relationship`

    Phase relationship
    ------------------
    See :ref:`Mirror and beamsplitter phase relationships <beamsplitter_phase>`
    for more details on the phase relationship to ensure energy conservation
    that is used in |Finesse|.

    The transmission and reflection phase relationship can be changed per mirror
    by setting the ``imaginary_transmission`` to either real or imaginary. By
    default this is imaginary (True), so a :math:`\I` phase on transmission. If set to
    be the real convention then the phase is 0 on transmission and 180 degrees
    on reflection on the port 1 side.

    Ports
    -------
    The order of the ports is shown below.
    In a typical Michelson interferometer
    the order of the ports is:
    input-reflection-transmission-output.

    .. figure:: ../../../../resources/beamsplitter.svg
        :align: center

    Parameters
    ----------

    Listed below are the parameters of the beamsplitter component. Certain parameters
    can be changed during a simulation and some cannot, which is highlighted in the `can
    change during simulation` column. These changeable parameters can be used by actions
    such as ``xaxis`` or ``change``. Those that cannot must be changed before a
    simulation is run.

    .. jupyter-execute::
        :hide-code:

        from finesse.utilities.misc import doc_element_parameter_table
        from finesse.components import Beamsplitter
        doc_element_parameter_table(Beamsplitter)
