.. include:: /defs.hrst

.. _propagating_beams:

Beam propagation
~~~~~~~~~~~~~~~~

|Finesse| provides a tool-set of beam tracing and mode matching functions which can be used
outside of a simulation context. These functions allow for arbitrary beam propagation over
any optical path of a given configuration - supporting both numeric and symbolic calculations.

The primary function recommended for most beam propagation analyses is :func:`.propagate_beam`,
also callable from a model via :meth:`.Model.propagate_beam`.

The :func:`.propagate_beam` function
````````````````````````````````````

As noted in the API documentation linked above, this function can take any optical path of
a defined model and propagate an arbitrary beam from the start node to the end node of the
path.

Here we will use a proposed, preliminary design of the Einstein Telescope Low-Frequency (ET-LF)
signal recycling cavity (SRC), complete with arm telescopes, to highlight how this function
can be used. The model is defined below via |Finesse| kat-file syntax (see :ref:`syntax`).

We can call :func:`.propagate_beam` using any two optical nodes as the targets, in this case
we propagate the beam from the ITM to the SRM.

Note that we can use :class:`.Port` objects as the end points too, in which case the `from_node`
argument is deduced to be the output optical node of the port and `to_node` will be the input
optical node of the other port. In our example, the line below is equivalent to the above.

By specifying the two end nodes / ports, the optical path between these points will be determined
in the function. This is generally a fast operation, however it is likely the slowest of all operations
carried out by the :func:`.propagate_beam` function as a whole. Therefore, in the rare case where this
function is being called in a large loop, it makes sense to pre-compute the optical path and pass this
instead. An example of this is shown below, again equivalent to the above.

One thing you may note from this type of call to :func:`.propagate_beam` is that no input beam parameter
(`q_in`) argument has been specified. This means that this argument will be automatically deduced
from the model via an internal :meth:`.Model.beam_trace` call - where the beam parameter at the
input node of the path is then accessed and used as the `q_in` argument. A custom beam parameter
can be used by specifying a `q_in` argument explicity (this can be a complex number or a
:class:`.BeamParam` instance).

Another aspect to take into account is that :func:`.propagate_beam` operates on a single plane
(i.e. 'x' for the tangential plane, 'y' for the sagittal plane). By default, the tangential plane
is used. This can be changed to sagittal by specifying ``direction='y'`` as an argument.

The return value of :func:`.propagate_beam` is a :class:`.PropagationSolution` instance. We will
look at the various properties and methods this class provides below, in the context of our example.

.. rubric:: Plotting properties of the beam propagation

One of the most common use-cases is to plot a beam trace, in order to see how, in particular, the
beam size and accumulated Gouy phase evolve over a path. This is as simple as calling
:meth:`.PropagationSolution.plot` on the resulting solution. An example is given below for the call in
the above section.

The `name_xoffsets` and `name_yoffsets` arguments are optional and provide a way of shifting the
positions of the component names on the figure (in terms of data coordinates) to avoid clashes.

Just the beam-sizes, for example, can also be plotted.

The wavefront curvature is not plotted by default with a call to :meth:`.PropagationSolution.plot` but
this can be plotted separately too with :meth:`.PropagationSolution.plot_curvatures` or along with the
others via giving ``"all"`` as the first argument to this method.

.. rubric:: Printing propagation data

As well as plotting, one can also display useful data associated with a beam propagation by simply
printing the solution object. For our example here, this results in:

A matrix of distances, in metres, between all the optics in the propagation can also be printed:

These values can all be scaled to change the units, as described in
:meth:`.PropagationSolution.print_distances_matrix`.

.. rubric:: Accessing beam properties

:class:`.PropagationSolution` provides various methods for accessing physical properties
of the beam at any point along the computed path. All of these relevant methods
derive from :meth:`.PropagationSolution.q` (i.e. the beam parameter), so here we will
explore the options available for accessing ``q`` at different locations.

The simplest case is to provide an :class:`.OpticalNode` instance to get the beam parameter
at this node:

in the example above we grab the beam parameter at the input node of the second port of the
beam splitter (coming from the ZM1 optic). Whilst ``IFO.BS.p2.o`` (i.e. the output node of
this port) is technically not traced in the given path, we can still access the beam parameter
at this node as the beam tracing assumes that opposite node beam parameters are the reverse
of the forward node (i.e. :math:`-q^*`):

Beam parameters can also be accessed by passing components or component names. By default, this
will result in the following for a component in the traced path:

Here we access the beam parameter(s) at the ZM1 optic. As there are two ports through which the
beam propagates in this case, the return value of this method is a dict of the two optical nodes
encountered and their associated beam parameters.

When specifying components as the location argument, one can also use the ``which`` keyword-argument
to decide which beam parameter at the component to return. This argument, if given, can either be "in"
or "out". We define "in" to mean the first node encountered in the propagation and "out" as the second.
Taking the example of the ZM1 optic again, if we use ``which="in"`` then we will get the beam parameter
corresponding to ``IFO.ZM1.p2.i`` (as we propagated from ITM to SRM):

Notice also that we used "ZM1" here rather than the component itself, as strings of the component name
are allowed too.

.. note::

    Any beam parameter value returned by :meth:`.PropagationSolution.q` will be
    a :class:`.BeamParam` instance, meaning all the various properties of this
    can be accessed as usual. :class:`.PropagationSolution` does provide some
    shortcuts for the key parameters (such as beam-size with :meth:`.PropagationSolution.w`),
    however, so the choice is up to the user as to whether to access like this:

    or like this:

.. rubric:: Obtaining cumulative Gouy phases

It can be useful to see accumulated Gouy phases over segments of the traced path too, and
:class:`.PropagationSolution` provides methods to obtain these. These phases are always
given in degrees.

To obtain the total accumulated Gouy phase over the full traced path one can simply do:

Accumulated Gouy phase over a specific sequence of spaces can be retrieved with
:meth:`.PropagationSolution.acc_gouy`, e.g:

gives the Gouy phase accumulated from the ITM lens to ZM1 (or vice-versa). And finally, the
Gouy phase accumulated up to a specific point can be obtained with
:meth:`.PropagationSolution.acc_gouy_up_to`. This gets the cumulative Gouy phase from the starting
node of the propagation up to the specified point. Similarly to accessing beam properties, this
point can be an :class:`.OpticalNode` instance or a component or name of a component. For example,
the below retrieves the accumulated Gouy phase from the ITM to BS:


Symbolic beam propagation
`````````````````````````

The default behaviour of :func:`.propagate_beam` is to use the current values of each parameter,
returning non-symbolic data in the :class:`.PropagationSolution` instance. Another way to use
this function is to switch on the `symbolic` flag - resulting in symbolic expressions for all
beam parameters, Gouy phases and ABCD matrices at each point in the solution.

Using the example file from above again, we can simply call:

to compute a symbolic propagated beam solution. Accessing beam properties (such as the beam
parameter via :meth:`.PropagationSolution.q`) will now return a symbolic expression rather
than just a numeric value. Note that in the case of :meth:`.PropagationSolution.q`, a
:class:`.BeamParam` instance is still returned but this will be a symbolic beam parameter (as
indicated by the :attr:`.BeamParam.symbolic` flag).

.. rubric:: Plotting symbolic beam propagations

Plotting of the solution is supported, with the added option of substituting parameters
in the :meth:`.PropagationSolution.plot` call. An example is given below, where the RoC
of ZM1 is changed from :math:`R_c = -50` m to :math:`R_c = -70` m, and the distance between
the two telescope mirrors (ZM1 , ZM2) is reduced to 30 metres:

If ``subs`` is not given, then the current value of each parameter will be used.

Animation of a symbolic :class:`.PropagationSolution` is also supported via the method
:meth:`.PropagationSolution.animate`. This method expects at least one array-like parameter
substitution in the ``subs`` dict in order to perform the animation over this parameter
scan. For example, we can see how the beam sizes and accumulated Gouy phases change as
we scan over the telescope length via:

.. rubric:: Evaluating symbolic beam properties

The true power of symbolic :class:`.PropagationSolution` objects comes from the ability to
obtain symbolic expressions for any geometric property of the beam at any point in the traced
path. Accessing these properties is performed in exactly the same way as detailed in the
"Accessing beam properties" section above.

As an example, we can obtain a symbolic expression for the beam size on ZM1 with:

These symbolic expressions also support :class:`numpy.ndarray` type arguments, allowing for
evaluation over N-dimensional arrays. For example, we can evaluate the beam size at ZM1
over a range of ITM lens focal lengths and plot the results:
