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

    cdef list workspaces = sim.workspaces

    cdef Py_ssize_t i
    cdef Py_ssize_t pindex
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

        ws = get_conn_ws(workspaces, p.owner)
        if ws is None:
            raise ValueError(
                "Bug encountered! Could not find a workspace corresponding "
                f"to the connector of name {p.owner.name}."
            )

        pindex = (<BaseCValues>ws.values).params.index(p.name)
        ex.variables[i] = te_variable(pname.encode("UTF-8"), ws.chprm_target[pindex])

    cdef int err
    ex.expr = te_compile(op_str.encode("UTF-8"), ex.variables, Nparams, &err)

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

cdef double cy_expr_eval(cy_expr* ex) nogil:
    return te_eval(ex.expr)


cdef ElementWorkspace get_conn_ws(list workspaces, object connector):
    cdef:
        Py_ssize_t N = len(workspaces)
        Py_ssize_t i

    for i in range(N):
        if workspaces[i].owner is connector:
            return workspaces[i]

    return None
