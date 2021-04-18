Mirror
~~~~~~

.. kat:element:: mirror

Tunable Parameters
******************

Listed below are the parameters that can be tuned at a mirror whilst a simulation is running.
These can be used by actions such as ``xaxis`` or ``change``.

.. jupyter-execute::
    :hide-code:

    import finesse
    import tabulate
    from IPython.core.display import display, HTML
    from functools import partial
    
    def my_html_row_with_attrs(celltag, cell_values, colwidths, colaligns):
        alignment = { "left":    '',
                      "right":   ' style="text-align: right;"',
                      "center":  ' style="text-align: center;"',
                      "decimal": ' style="text-align: right;"' }
        values_with_attrs =\
            ["<{0}{1} class=\"my-cell\">{2}</{0}>"
                .format(celltag, alignment.get(a, ''), c)
             for c, a in zip(cell_values, colaligns)]
        return "<tr class=\"my-row\">" + \
                "".join(values_with_attrs).rstrip() + \
                "</tr>"
    
    SphinxTable = tabulate.TableFormat(
        lineabove=tabulate.Line("<table class=\"docutils align-default\">", "", "", ""),
        linebelowheader=None,
        linebetweenrows=None,
        linebelow=tabulate.Line("</table>", "", "", ""),
        headerrow=partial(my_html_row_with_attrs, "th"),
        datarow=partial(my_html_row_with_attrs, "td"),
        padding=0,
        with_header_hide=None
    )
    
    tbl = [(p.name, p.description, p.units) for p in finesse.element.ModelElement._param_dict[finesse.components.Mirror][::-1] ]
    a = tabulate.tabulate(tbl, tablefmt=SphinxTable, headers=("Name", "Description", "Units"))
    HTML(a)


Coordinate systems
******************

There are various coordinate systems involved in modelling the mirror component. Each mechanical and optical node has
an associated coordinate system. Shown in the figure below are the coordinate systems for the optical ``p1`` (Port 1)
and the mechanical mode ``mech``.

.. image:: ../../../images/coordinates.svg
    :align: center
    :width: 80%

The optical nodes, as for all optical nodes for any component, are in a left-handed coordinate system, shown in blue. The incoming and
output going nodes represent the beam in the incident plane. For a mirror the angle of incidence is fixed to zero, :math:`\alpha=0`.
A beamsplitter component is exactly the same as a mirror component, except that the angle of incidence can be non-zero.
The outgoing node is a reflection of the incoming in the z and x coordinates.

The mechanical node coordiante system is shown in black and is a right-handed coordinate system. A positive z motion is the surface
normal of mirror surface going in the port 1 direction. Yaw and pitch are right-handed rotations around the y and x axes respectively.
    

Signals
*******

Signals can be excited by injecting a signal into the relevant electrical or mechanical node at a component.
The mirror component only has mechanical signals. 

Longitudinal motions
....................

Small longitudinal oscillations can be excited directly by using the ``mirror.mech.z`` (whose units are meters) or
by applying a force ``mirror.mech.F_z`` (units of Newtons). If no suspension is attached to the mirror then
applying a force will not move the mirror.

When the longitudinal motion is driven any carrier light reflected from the mirror surface will be phase modulated.
This creates upper and lower signal sidebands around each carrier. Mathematically, the amount of sideband generated,
:math:`a_{\pm}`, is linearly proportional to induced motion, :math:`z`. The higher order mode vector for the upper
or lower sideband generated at the outgoing node of port 1 will be

.. math::

    \hat{a}_{\pm} = -\I k_{\pm} r z^{\pm} \hat{E}_{c}^{i} \exp\left(\I\frac{k_\pm-k_c}{k_0}\phi\right) 

Where :math:`\hat{E}_{c}^{i}` is a vector of carrier higher order modes, :math:`r` the mirror reflectivity, and
:math:`\phi` the mirror tuning in radians. :math:`z^{\pm}` is defined as :math:`z^+ \equiv z` and :math:`z^- \equiv z^\ast`. 
The wavenumbers :math:`k_{\pm}`, :math:`k_{c}`, and :math:`k_{0}` are for the sideband, carrier, and the default wavelength.
Sidebands generated from reflection on the port 2 side will have a 180 degree phase shift relative to the port 1.

Yaw and pitch rotations
.......................

Small rotational oscillations can be excited by using the ``mirror.mech.yaw`` and  ``mirror.mech.pitch``
both in units of radians. Torques can also be applied by using the  ``mirror.mech.F_yaw`` or  ``mirror.mech.F_pitch``.
If no suspension is attached to the mirror then applying a force will not rotate the mirror.

When either yaw or pitch is driven any carrier light reflected from the surfaces has a linear phase shifted applied
to its wavefront, thus tilting it.

.. math::

    \hat{a}_{\pm} = -\I k_{\pm} r \beta^{\pm} \mathbf{K}_{y/p} \hat{E}_{c}^{i} \exp\left(\I\frac{k_\pm-k_c}{k_0}\phi\right) 

The terms are the same as for the longitudinal equation except for :math:`\beta^\pm` which is the misalignment
equivalent of :math:`z^\pm` for either pitch or yaw, and :math:`\mathbf{K}_{y/p}` which is the mode scattering matrix
for pitch or yaw for some linearised unit radian alignment change.