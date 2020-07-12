
cdef class TraceForest:
    cdef readonly:
        list forest
        Py_ssize_t N_trees
        Py_ssize_t num_source_trees # trees from a source (cavity source node or gauss)
        # determined in make_changing_forest, used for component matrix re-fill flag setting
        set changing_components

        list cavities
        dict gausses

        object model
    cdef:
        list all_cavity_nodes

    cpdef void plant(self, list cavities, dict gausses, object startnode)
    cpdef void clear(self)

    cpdef void _add_internal_cavity_trees(self, list cavities)
    cpdef void _add_external_cavity_trees(self)
    cpdef void add_cavity_trees(self, list cavities)

    cpdef void add_gauss_trees(self, dict gausses, object startnode)

    cpdef void add_beamsplitter_branch_trees(self)

    cpdef set find_untraversed_nodes(self)

    cpdef object find_dependency_from_node(self, object node, bint include_opposite=?)
    cpdef list gather_nodes(self)

    cdef object node_from_name(self, name)

    cdef TraceForest make_changing_forest(self)
    cpdef set gather_changing_components(self)
    cdef void _count_source_trees(self)

    cpdef void trim(self)

    cpdef draw(self)


cdef class TraceTree:
    cdef readonly:
        TraceTree parent
        TraceTree left
        TraceTree right

        object dependency
        object node

        bint is_x_changing
        bint is_y_changing

        bint is_source

        double[:, ::1] left_abcd_x
        double[:, ::1] left_abcd_y
        double[:, ::1] right_abcd_x
        double[:, ::1] right_abcd_y
        bint is_left_surf_refl

        double nr

    cdef:
        Py_ssize_t node_id
        Py_ssize_t opp_node_id

    @staticmethod
    cdef TraceTree initialise(
        object node, object dependency, bint* is_dependency_changing=?
    )

    cpdef TraceTree add_left(self, TraceTree sub_tree)
    cpdef TraceTree add_right(self, TraceTree sub_tree)

    cpdef bint remove_left(self)
    cpdef bint remove_right(self)

    cdef void trim_at_nodes(self, list nodes, bint include_opposite=?)

    cdef TraceTree _propagate_find_tree_at_node(
        self,
        TraceTree tree,
        object node,
        bint include_opposite,
    )
    cpdef TraceTree find_tree_at_node(self, object node, bint include_opposite=?)

    @staticmethod
    cdef bint subtrees_changing(TraceTree sub_tree)
    cpdef bint is_changing(self, bint recursive=?)

    cdef list get_broadest_changing_subtrees(self)
    cpdef draw(self, unicode left_pad=?)


cdef bint is_abcd_changing(object[:, ::1] M)

cpdef void update_rt_abcd(
    TraceTree tree,
    double[:, ::1] ABCDx,
    double[:, ::1] ABCDy
)
