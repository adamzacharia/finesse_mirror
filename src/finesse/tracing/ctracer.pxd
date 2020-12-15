
cdef class TraceForest:
    cdef public:
        bint symmetric # Should beam traces on this forest set opposite node q to -q*?

    cdef readonly:
        list forest
        Py_ssize_t N_trees
        Py_ssize_t num_source_trees # trees from a source (cavity source node or gauss)
        # determined in make_changing_forest, used for component matrix re-fill flag setting
        set changing_components

        list cavities # the stable cavities in the model
        dict gausses
        dict priority_map # Map of cavity / gauss objects to index of priority for tracing

        object model

    cdef:
        list node_coverage
        list internal_cavity_nodes

    cpdef void clear(self)

    cdef int _add_internal_cavity_trees(self, list cavities) except -1
    cdef int _add_external_cavity_trees(self) except -1
    cdef int add_cavity_trees(self, list cavities) except -1

    cdef int add_gauss_trees(self, dict gausses, object startnode) except -1

    cdef int add_beamsplitter_branch_trees(self) except -1

    cpdef set find_untraversed_nodes(self)

    cpdef object find_dependency_from_node(self, object node)
    cpdef set gather_nodes(self)

    cdef object node_from_name(self, name)

    cdef TraceForest make_changing_forest(self)
    cpdef set gather_changing_components(self)
    cdef void _count_source_trees(self)

    cdef void trim(self)

    cpdef draw(self)
    cpdef draw_by_order(self)


cdef class TraceTree:
    cdef readonly:
        TraceTree parent
        TraceTree left
        TraceTree right

        # Either a Cavity or a Gauss
        object dependency
        object node

        bint is_x_changing
        bint is_y_changing

        # Is this tree an internal cavity representation or directly
        # froma Gauss command node?
        bint is_source

        # Numeric views on the component ABCD matrices - the initial
        # numeric ABCD memory for each component is only ever modified,
        # never re-allocated, so these views will always be valid
        double[:, ::1] left_abcd_x
        double[:, ::1] left_abcd_y
        double[:, ::1] right_abcd_x
        double[:, ::1] right_abcd_y
        # Is the left tree a reflection from a surface? Important for
        # computing composite / round-trip ABCDs so co-ordinate transformation
        # in x plane can be taken into account
        bint is_left_surf_refl

        # Symbolic ABCD views - only to be used for utility beam tracing code
        # such as computing a composite ABCD matrix over a path
        object[:, ::1] sym_left_abcd_x
        object[:, ::1] sym_left_abcd_y
        object[:, ::1] sym_right_abcd_x
        object[:, ::1] sym_right_abcd_y

        double nr

    cdef:
        # Indices of the node (and opposite for symmetric tracing) to be
        # set and used by a BaseSimulation
        Py_ssize_t node_id
        Py_ssize_t opp_node_id

    @staticmethod
    cdef TraceTree initialise(
        object node, object dependency, bint* is_dependency_changing=?
    )

    @staticmethod
    cdef TraceTree from_path(list path)

    cpdef TraceTree add_left(self, TraceTree sub_tree)
    cpdef TraceTree add_right(self, TraceTree sub_tree)

    cpdef bint remove_left(self)
    cpdef bint remove_right(self)

    cdef void trim_at_nodes(
        self, list nodes, bint include_opposite=?
    )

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


cpdef bint any_node_in_subtrees(TraceTree tree, list nodes, bint include_opposite=?)

cpdef TraceTree get_last_left_branch(TraceTree tree)

cpdef bint is_abcd_changing(object[:, ::1] M)

cpdef double refractive_index(object port)

cpdef void update_rt_abcd(
    TraceTree tree,
    double[:, ::1] ABCDx,
    double[:, ::1] ABCDy
)
