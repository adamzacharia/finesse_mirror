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

.. jupyter-execute::

    import finesse
    finesse.configure(plotting=True)

    IFO = finesse.Model()
    IFO.parse("""
    ### L0 -> BS -> YARM of ET-LF
    # input
    l L0 P=1
    s l0 L0.p1 BS.p1 L=10

    # Main beam splitter
    bs BS T=0.5 L=37.5u alpha=60
    s BSsub1 BS.p3 BSAR1.p1 L=0.07478 nr=1.44963098985906
    s BSsub2 BS.p4 BSAR2.p1 L=0.07478 nr=1.44963098985906
    bs BSAR1 R=50u L=0 alpha=-36.6847
    bs BSAR2 R=50u L=0 alpha=36.6847

    # Y arm telescope
    s lBS_ZM1 BS.p2 ZM1.p1 L=70
    bs ZM1 T=250u L=37.5u Rc=-50
    s lZM1_ZM2 ZM1.p2 ZM2.p1 L=50
    bs ZM2 T=0 L=37.5u Rc=-82.5
    s lZM2_ITMlens ZM2.p2 ITM_lens.p1 L=52.5

    lens ITM_lens 75
    s lITM_th2 ITM_lens.p2 ITMAR.p1 L=0

    # Y arm input mirror
    m ITMAR R=0 L=20u
    s ITMsub ITMAR.p2 ITM.p1 L=0.2 nr=3.42009
    m ITM T=7000u L=37.5u Rc=-5580

    # Y arm length
    s l_arm ITM.p2 ETM.p1 L=10k

    # Y arm end mirror
    m ETM T=6u L=37.5u Rc=5580
    s ETMsub ETM.p2 ETMAR.p1 L=0.2 nr=3.42009
    m ETMAR R=0 L=500u

    # SRM
    s lBS_SRM BSAR2.p3 SRM.p1 L=10

    m SRM T=0.2 L=0 Rc=-9410
    s SRMsub SRM.p2 SRMAR.p1 L=0.0749 nr=3.42009
    m SRMAR R=0 L=50n

    # cavities
    cav cavARM ITM.p2
    cav cavSRC SRM.p1 ITM.p1.i

    lambda 1550n
    """)

We can call :func:`.propagate_beam` using any two optical nodes as the targets, in this case
we propagate the beam from the ITM to the SRM.

.. jupyter-execute::

    ps = IFO.propagate_beam(IFO.ITM.p1.o, IFO.SRM.p1.i)

Note that we can use :class:`.Port` objects as the end points too, in which case the `from_node`
argument is deduced to be the output optical node of the port and `to_node` will be the input
optical node of the other port. In our example, the line below is equivalent to the above.

.. jupyter-execute::

    ps = IFO.propagate_beam(IFO.ITM.p1, IFO.SRM.p1)

By specifying the two end nodes / ports, the optical path between these points will be determined
in the function. This is generally a fast operation, however it is likely the slowest of all operations
carried out by the :func:`.propagate_beam` function as a whole. Therefore, in the rare case where this
function is being called in a large loop, it makes sense to pre-compute the optical path and pass this
instead. An example of this is shown below, again equivalent to the above.

.. jupyter-execute::

    ITM_TO_SRM = IFO.path(IFO.ITM.p1, IFO.SRM.p1)
    ps = IFO.propagate_beam(path=ITM_TO_SRM)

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

.. jupyter-execute::

    ps.plot();

Just the beam-sizes, for example, can also be plotted.

.. jupyter-execute::

    ps.plot_beamsizes();

The wavefront curvature is not plotted by default with a call to :meth:`.PropagationSolution.plot` but
this can be plotted separately too with :meth:`.PropagationSolution.plot_curvatures` or along with the
others via giving ``"all"`` as the first argument to this method.

Positions of the component names can be adjusted on the plot to avoid clashes using the `name_xoffsets`
and `name_yoffsets` arguments; where offsets are given in data co-ordinates. See the example below.

.. jupyter-execute::

    ps.plot(
        name_xoffsets={"ITM_lens": 10, "SRM": 10},
        name_yoffsets={"ITM_lens": 10},
    );

.. rubric:: Printing propagation data

As well as plotting, one can also display useful data associated with a beam propagation by simply
printing the solution object. For our example here, this results in:

.. jupyter-execute::

    print(ps)

A matrix of distances, in metres, between all the optics in the propagation can also be printed:

.. jupyter-execute::

    ps.print_distances_matrix()

These values can all be scaled to change the units, as described in
:meth:`.PropagationSolution.print_distances_matrix`.

.. rubric:: Accessing beam properties

:class:`.PropagationSolution` provides various methods for accessing physical properties
of the beam at any point along the computed path. All of these relevant methods
derive from :meth:`.PropagationSolution.q` (i.e. the beam parameter), so here we will
explore the options available for accessing ``q`` at different locations.

The simplest case is to provide an :class:`.OpticalNode` instance to get the beam parameter
at this node:

.. jupyter-execute::

    print(ps.q(IFO.BS.p2.i))

in the example above we grab the beam parameter at the input node of the second port of the
beam splitter (coming from the ZM1 optic). Whilst ``IFO.BS.p2.o`` (i.e. the output node of
this port) is technically not traced in the given path, we can still access the beam parameter
at this node as the beam tracing assumes that opposite node beam parameters are the reverse
of the forward node (i.e. :math:`-q^*`):

.. jupyter-execute::

    print(ps.q(IFO.BS.p2.o))

Beam parameters can also be accessed by passing components or component names. By default, this
will result in the following for a component in the traced path:

.. jupyter-execute::

    zm1_qs = ps.q(IFO.ZM1)
    print("Beam parameters at ZM1")
    for k, v in zm1_qs.items():
        print(f"q at {k} = {v.q}")

Here we access the beam parameter(s) at the ZM1 optic. As there are two ports through which the
beam propagates in this case, the return value of this method is a dict of the two optical nodes
encountered and their associated beam parameters.

When specifying components as the location argument, one can also use the ``which`` keyword-argument
to decide which beam parameter at the component to return. This argument, if given, can either be "in"
or "out". We define "in" to mean the first node encountered in the propagation and "out" as the second.
Taking the example of the ZM1 optic again, if we use ``which="in"`` then we will get the beam parameter
corresponding to ``IFO.ZM1.p2.i`` (as we propagated from ITM to SRM):

.. jupyter-execute::

    print(ps.q("ZM1", which="in"))

Notice also that we used "ZM1" here rather than the component itself, as strings of the component name
are allowed too.

.. note::

    Any beam parameter value returned by :meth:`.PropagationSolution.q` will be
    a :class:`.BeamParam` instance, meaning all the various properties of this
    can be accessed as usual. :class:`.PropagationSolution` does provide some
    shortcuts for the key parameters (such as beam-size with :meth:`.PropagationSolution.w`),
    however, so the choice is up to the user as to whether to access like this:

    .. jupyter-execute::

        ps.q(IFO.BS.p2.i).w

    or like this:

    .. jupyter-execute::

        ps.w(IFO.BS.p2.i)

.. rubric:: Obtaining cumulative Gouy phases

It can be useful to see accumulated Gouy phases over segments of the traced path too, and
:class:`.PropagationSolution` provides methods to obtain these. These phases are always
given in degrees.

To obtain the total accumulated Gouy phase over the full traced path one can simply do:

.. jupyter-execute::

    ps.total_acc_gouy

Accumulated Gouy phase over a specific sequence of spaces can be retrieved with
:meth:`.PropagationSolution.acc_gouy`, e.g:

.. jupyter-execute::

    ps.acc_gouy("lZM2_ITMlens", "lZM1_ZM2")

gives the Gouy phase accumulated from the ITM lens to ZM1 (or vice-versa). And finally, the
Gouy phase accumulated up to a specific point can be obtained with
:meth:`.PropagationSolution.acc_gouy_up_to`. This gets the cumulative Gouy phase from the starting
node of the propagation up to the specified point. Similarly to accessing beam properties, this
point can be an :class:`.OpticalNode` instance or a component or name of a component. For example,
the below retrieves the accumulated Gouy phase from the ITM to BS:

.. jupyter-execute::

    ps.acc_gouy_up_to("BS")
