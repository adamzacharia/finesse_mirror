# distutils: sources = src/finesse/tinyexpr.c
# distutils: include_dirs = src/finesse/
# cython: profile=True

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
    cdef list params = operation.parameters()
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

        # Get name into a form corresponding to tinyexpr variable grammar
        param_name = pref.name
        pname = param_name.replace(".", "_").lower()
        op_str = op_str.replace(param_name, pname)

        ws = get_associated_workspace(conn_workspaces, var_workspaces, p.owner)
        if ws is None:
            raise ValueError(
                "Bug encountered! Could not find a workspace corresponding "
                f"to the connector of name {p.owner.name}."
            )

        pindex = get_chprm_index(ws, p.name)
        if pindex == -1:
            raise ValueError(
                "Bug encountered! Could not find index corresponding "
                f"to the changing parameter of name {p.name}."
            )

        byte_param_str = pname.encode("UTF-8")
        ex.variables[i] = te_variable(byte_param_str, ws.chprm_target[pindex])

    cdef int err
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
