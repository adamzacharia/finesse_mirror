.. include:: /defs.hrst

Defining the modal basis
~~~~~~~~~~~~~~~~~~~~~~~~

Using the correct modal basis (via beam parameters) at each point
in the model configuration is important for computing couplings
through :ref:`scatter_matrices` and other quantities such as the
spatial distribution :math:`u_{nm}` used for, e.g., calculating beam
profiles. For these reasons, it is necessary to understand how
|Finesse| sets beam parameters at nodes and how you can use this
information to model the systems that you are investigating.

Complete details on the beam tracing algorithm of |Finesse| are
included in :ref:`tracing_manual`, this page will focus on how to
use cavities and manual setting of beam parameters.

Using cavity objects
````````````````````

It is important in any analysis involving cavities that HOM couplings
are computed using a (propagated) cavity eigenmode as the basis. If the
beam parameters at nodes inside a cavity get set to values which are not
equal to the corresponding cavity eigenmode then we can get mismatches where
there shouldn't be any and / or matches where there should be mismatches.

A key role of the :class:`.Cavity` object is to prevent this from happening
by influencing the beam tracing algorithm when instances of this class
are present in a model. The eigenmodes of all cavities in a model are computed
upon adding it to the model and these are then used to set beam parameters
in the rest of the model via propagating them through the ABCD matrix formalism,
see :ref:`transforming_beam_param` for details on this.

.. rubric:: Adding cavities to a model

:class:`.Cavity` objects can be added to a model in the standard way via a call
to :meth:`.Model.add` using the Python API. The constructor of the Cavity class
requires a `name` for the cavity and the `source` node (i.e. starting point) of the
cavity; with an optional `via` node if the cavity path should traverse via a specific
node.

For simple cavities where the surfaces are not bounded (on the inside of the cavity
path) by AR / HR coating surfaces, you only ever need to specify the `source` node. The
cavity path will then be determined automatically from just this node. An example of this
is shown below, using a simple Fabry-Perot type cavity model:


If you have a model with AR / HR coatings at surfaces then you will need to specify the `via`
node argument in order for the cavity path to include the surface itself. See the example below:


You can see from this cavity path that the cavity "end" point is ITMAR, **not** ITM, as
by default the cavity will find the shortest path back to the source node. To correct this,
you must use the `via` node:

.. rubric:: Showing the importance of including Cavity objects

Below is an example highlighting the importance of including Cavity objects
in a model for HOM modelling. In this example, the detuning of the input
mirror of a Fabry-Perot cavity is scanned whilst the power on transmission
is detected.

Now we add a Cavity object to the model and run it again, we also display
the mismatches that are now present in the system due to the manually set
beam parameter at the laser and the beam parameters automatically set in
the cavity based on its eigenmode. See :ref:`mismatches_usage` for details
on the :meth:`.Model.print_mismatches` method and more.

And then plot the results of each to show the difference:

From this plot you can see that with the cavity included we get the expected resonance
peaks corresponding to the fundamental (TEM00) mode and the 02/20 and 04/40 modes; the
latter arising due to the mismatch present within the system. Without the cavity object
present, the transmitted power trace obtained is nonsensical.


Defining manual beam parameters
```````````````````````````````

.. todo:: Document using gauss commands and setting qs at nodes via python API
