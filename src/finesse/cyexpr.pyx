# distutils: sources = src/finesse/tinyexpr.c
# distutils: include_dirs = src/finesse/
# cython: profile=True

"""Compiled symbolic expressions used internally via parameters and element workspaces.

This sub-module only exposes C code so can only be used by other Cython
extensions. The symbolic expression struct ``cy_expr`` is used in workspaces
(see :class:`.ElementWorkspace`) and parameter code (see :class:`.Parameter`)
for quick evaluation of changing symbolic expressions.

The ``cy_expr`` struct, and associated functions, are wrappers around the C
based math parsing and evaluation engine, `tinyexpr <https://github.com/codeplea/tinyexpr>`_.
"""

from libc.stdlib cimport malloc, free

from .element cimport BaseCValues, ElementWorkspace

cdef cy_expr* cy_expr_new() nogil:
    cdef cy_expr* ce_p = <cy_expr*> malloc(sizeof(cy_expr))
    ce_p.expr = NULL
    ce_p.variables = NULL
    return ce_p

cdef int cy_expr_init(
    cy_expr* ex,
    object operation,
    object sim
) except -1:
    cdef str op_str = str(operation)
    cdef list params = operation.parameters() # get the dependent parameter-refs
    cdef int Nparams = len(params)

    ex.variables = <te_variable*> malloc(Nparams * sizeof(te_variable))
    if not ex.variables:
        raise MemoryError()

    cdef list conn_workspaces = sim.workspaces
    cdef list var_workspaces = sim.variable_workspaces

    cdef Py_ssize_t i
    cdef int pindex
    cdef str param_name, pname
    cdef Parameter p
    cdef ElementWorkspace ws
    for i in range(Nparams):
        pref = params[i] # the ParameterRef object
        p = pref.parameter

        # Get name into a form corresponding to tinyexpr variable grammar, rules
        # are *start with lowercase letter* followed by any combination of:
        # - lower case letters a through z,
        # - digits 0 through 9,
        # - and underscore,
        param_name = pref.name
        pname = param_name.replace(".", "_").lower() # i.e. replace "comp.PaRaM" with "comp_param"
        # replace the corresponding parameter name in the operation string
        op_str = op_str.replace(param_name, pname)
        # Also need to replace "quantity**n" with "quantity^n" as te expects powers in this form
        op_str = op_str.replace("**", "^")

        # NOTE (sjr) Need to get workspace corresponding to the parameter currently
        #            as there is no double value field in Parameter that we can take
        #            an address of at the moment
        #            TODO (sjr) *If we do end up storing a double value in Parameter* then
        #                       all this can be replaced and second arg to te_variable
        #                       below can then just be the address of this double field
        ws = get_associated_workspace(conn_workspaces, var_workspaces, p.owner)
        if ws is None:
            raise ValueError(
                "Bug encountered! Could not find a workspace corresponding "
                f"to the connector of name {p.owner.name}."
            )

        # Get the index of the changing parameter corresponding to its name
        # in the chprm field of ElementWorkspace
        # NOTE (sjr) Again (as above), don't need this if we implement a double value field in Parameter
        pindex = get_chprm_index(ws, p.name)
        if pindex == -1:
            raise ValueError(
                "Bug encountered! Could not find index corresponding "
                f"to the changing parameter of name {p.name}."
            )

        # Need to make a byte string to correspond to char* in C
        byte_param_str = pname.encode("UTF-8")
        ex.variables[i] = te_variable(byte_param_str, ws.chprm_target[pindex])

    cdef int err # position of parsing error in operation expression
    # Again make byte str of operation expression, and store it
    # in cy_expr instance for info / debugging purposes later
    byte_op_str = op_str.encode("UTF-8")
    ex.expression = byte_op_str
    ex.expr = te_compile(byte_op_str, ex.variables, Nparams, &err)

    if not ex.expr:
        error_loc_str = "    {m: <{pos}}^".format(m='', pos=str(err - 1))
        raise RuntimeError(
            "Bug encountered! Internal cy_expr parsing error on:\n"
           f"    {op_str}\n" +
            error_loc_str +
           f"\nError near here"
        )

    return 0

cdef void cy_expr_free(cy_expr* ex) nogil:
    if ex != NULL:
        if ex.expr != NULL:
            te_free(ex.expr)
        if ex.variables != NULL:
            free(ex.variables)

        free(ex)
        ex = NULL

cdef double cy_expr_eval(cy_expr* ex) nogil:
    return te_eval(ex.expr)


cdef int get_chprm_index(ElementWorkspace ws, pname):
    cdef:
        int i
        int N = ws.num_changing_parameters

    for i in range(N):
        if (<Parameter>ws.chprm[i]).name == pname:
            return i

    return -1


cdef ElementWorkspace get_associated_workspace(
    list connector_workspaces,
    list variable_workspaces,
    object connector,
):
    cdef:
        Py_ssize_t Nc = len(connector_workspaces)
        Py_ssize_t Nv = len(variable_workspaces)
        Py_ssize_t i

    for i in range(Nc):
        if connector_workspaces[i].owner is connector:
            return connector_workspaces[i]

    for i in range(Nv):
        if variable_workspaces[i].owner is connector:
            return variable_workspaces[i]

    return None
