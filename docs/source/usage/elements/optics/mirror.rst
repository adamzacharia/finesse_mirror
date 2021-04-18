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


Signals
*******

Signals can be excited by injecting a signal into the relevant electrical or mechanical node at a component.
The mirror only has mechanical signals.

Longitudinal motions
....................

Small longitudinal oscillations can be excited directly by using the ``mirror.mech.z`` (units meters) or
by applying a force ``mirror.mech.F_z`` (units Newtons). If no suspension is attached to the mirror then
applying a force will not move the mirror.

Yaw and pitch rotations
.......................

Small rotational oscillations can be excited by using the ``mirror.mech.yaw`` and  ``mirror.mech.pitch``
both in units of radians. Torques can also be applied by using the  ``mirror.mech.F_yaw`` or  ``mirror.mech.F_pitch``.
If no suspension is attached to the mirror then applying a force will not rotate the mirror.

