#cython: boundscheck=False, wraparound=False, initializedcheck=False
from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj
from finesse.cymath.gaussbeam cimport transform_q
from finesse.cymath.math cimport float_eq

cimport numpy as np
import numpy as np

import logging
from copy import copy

import networkx as nx

# TODO (sjr) Probably worth making BeamParam into a cdef class now
from finesse.gaussian import BeamParam, transform_beam_param
from finesse.exceptions import TotalReflectionError


LOGGER = logging.getLogger(__name__)


cdef class TraceForest:
    """Container class for all the invididual :class:`TraceTree` instances of
    a model / simulation.

    An instance of this class is stored in a :class:`.Model`. Determination
    of all the trace trees is performed on a call to :meth:`.Model.beam_trace`
    if a component has been added / removed since the last call; otherwise
    the cached forest stored in the class is used.

    The :class:`.BaseSimulation` also stores an instance of this class, constructed
    from the :class:`.Model` via calling `TraceForest.make_changing_forest`
    on the models' trace forest. The simulation trace forest is then a forest of
    *only* the trace trees that will have changing beam parameters during the simulation.
    """
    def __init__(self, object model):
        self.forest = []
        self.N_trees = 0
        self.num_source_trees = 0
        self.changing_components = set()

        self.cavities = []
        self.gausses = {}
        self.priority_map = {}

        self.symmetric = False

        self.model = model

        self.node_coverage = []
        self.internal_cavity_nodes = []

    def __deepcopy__(self, memo):
        raise RuntimeError("TraceForest instances cannot be copied.")

    def plant(self, list cavities, dict gausses, dict priority, object startnode):
        """Constructs and stores all the trace trees.

        Note that no matter what tracing priority is contained within the `priority`
        map or which node is selected as a `startnode`, the trace trees for the internal
        cavity traces (if any) are *always* the first trees planted in the forest.

        Parameters
        ----------
        cavities : list
            The stable cavities of the model.

        gausses : dict
            The `gauss_node : gauss_object` container of the model.

        priority : dict
            A map of `cavity / gauss object : priority_index` for determining
            order of tracing for objects.

        startnode : :class:`.OpticalNode`
            The node at which to begin planting the trace trees.
        """
        self.clear()
        self.priority_map = priority
        self.add_cavity_trees(cavities)
        self.add_gauss_trees(gausses, startnode)

        # remove common sub-trees sequentially
        self.trim()
        # update the node coverage list to take account
        # for changes made during trim
        self.node_coverage = list(self.gather_nodes())
        # add branch trees at beam splitters where the nodes weren't
        # reachable from a previous trace tree
        self.add_beamsplitter_branch_trees()

        cdef set diff = self.find_untraversed_nodes()
        if len(diff):
            raise RuntimeError(
                "Bug encountered! The following optical nodes are missing from the "
                f"model trace forest:\n{diff}"
            )

    cpdef void clear(self):
        """Clears the trace forest, removing all trace trees."""
        self.forest.clear()
        self.N_trees = 0
        self.num_source_trees = 0
        self.changing_components.clear()
        self.cavities.clear()
        self.gausses.clear()
        self.priority_map.clear()
        self.internal_cavity_nodes.clear()
        self.node_coverage.clear()

    # TODO (sjr) Opportunities for optimisations here. Can use same logic as
    #            in simulations as the network is frozen during a beam trace
    #            so can just use indices of nodes rather than nodes themselves
    #            -> allowing use of a C array to store trace results which can
    #               be converted to a Python dict once the trace is complete
    #            This is not a priority however, as building the trace forest
    #            itself takes the bulk of the time for an initial model trace, and
    #            then retraces in a simulation use the optimised tracing methods
    #            in BaseSimulation anyway.
    def full_beam_trace(self):
        """Performs a beam trace on all trace trees.

        This method will only be called from a :class:`.Model`. Retracing during
        a simulation is performed via the optimised :class:`.BaseSimulation`
        tracing routines.
        """
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

            double lambda0 = self.model.lambda0

            object node
            dict trace = {}

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]

            if tree.is_source:
                node = tree.node
                qx = tree.dependency.qx
                qy = tree.dependency.qy
                trace[node] = qx, qy
                if self.symmetric:
                    trace[node.opposite] = qx.reverse(), qy.reverse()

            propagate(tree, trace, lambda0, self.symmetric)

        return trace

    cdef int _add_internal_cavity_trees(self, list cavities) except -1:
        cdef:
            Py_ssize_t Ncavs = len(cavities)
            Py_ssize_t cav_idx
            object cav

        for cav_idx in range(Ncavs):
            cav = cavities[cav_idx]

            self.forest.append(TraceTree.from_cavity(cav))
            self.node_coverage.extend(cav.path.nodes_only)
            self.internal_cavity_nodes.extend(cav.path.nodes_only)
            self.N_trees += 1

        self.cavities = cavities
        return 0

    cdef int _add_external_cavity_trees(self) except -1:
        cdef:
            Py_ssize_t Ncavs = len(self.cavities)
            Py_ssize_t cav_idx
            object cav

            dict exit_nodes
            object source, target

            TraceTree new_tree

            int priority_index

        for cav_idx in range(Ncavs):
            cav = self.cavities[cav_idx]
            priority_index = self.priority_map.get(cav, -1)

            exit_nodes = cav.get_exit_nodes()
            for source, target in exit_nodes.items():
                new_tree = TraceTree.from_node(
                    target,
                    cav,
                    self.symmetric,
                    pre_node=source,
                    exclude=self.node_coverage,
                )
                if new_tree is not None:
                    if priority_index == -1 or Ncavs + priority_index >= self.N_trees:
                        self.forest.append(new_tree)
                    else:
                        self.forest.insert(Ncavs + priority_index, new_tree)
                    self.N_trees += 1

                    _gather_nodes(new_tree, self.node_coverage)

        return 0

    cdef int add_cavity_trees(self, list cavities) except -1:
        self._add_internal_cavity_trees(cavities)
        self._add_external_cavity_trees()

        return 0

    cdef int add_gauss_trees(self, dict gausses, object startnode) except -1:
        cdef:
            Py_ssize_t tree_idx

            TraceTree tree, new_tree, found, fp, fpp
            TraceTree rm_tree
            set trees_to_remove = set()

            Py_ssize_t Ncavs = len(self.cavities)
            int priority_index

        self.gausses = copy(gausses)
        for gauss_node, gauss in self.gausses.items():
            if gauss_node in self.internal_cavity_nodes:
                LOGGER.error(
                    "Gauss object %s is at an internal Cavity node (%s). Ignoring "
                    "this Gauss. Remove the corresponding Cavity object to "
                    "propagate this Gauss object instead.",
                    gauss.name,
                    gauss_node.full_name,
                )
                continue

            priority_index = self.priority_map.get(gauss, -1)
            # Find branches in trees already planted that contain the gauss node
            # or its opposite direction
            for tree_idx in range(self.N_trees):
                tree = self.forest[tree_idx]

                found = tree.find_tree_at_node(gauss_node, self.symmetric)
                if found is not None: # found a tree at the gauss node
                    fp = found.parent
                    if fp is not None: # this tree has a parent
                        # the parent node is an output i.e. a space exists between
                        # parent and the gauss -> so we want to remove parent too
                        if not fp.node.is_input:
                            fpp = fp.parent
                            if fpp is None: # parent has no parent so just remove the whole tree
                                trees_to_remove.add(tree)
                            else: # parent has a parent
                                if fp == fpp.left:
                                    fpp.remove_left()
                                else:
                                    fpp.remove_right()

                                # if the parent of parent has no remaining connections
                                # just remove the whole tree
                                if fpp.left is None and fpp.right is None and fpp.parent is None:
                                    trees_to_remove.add(tree)
                        else: # parent node is an input (no space between parent -> gauss)
                            if found == fp.left:
                                fp.remove_left()
                            else:
                                fp.remove_right()

                            if fp.left is None and fp.right is None and fp.parent is None:
                                trees_to_remove.add(tree)
                    else: # found tree has no parent so just remove the whole tree
                        trees_to_remove.add(tree)

            new_tree = TraceTree.from_node(
                gauss_node,
                gauss,
                self.symmetric,
                is_gauss=True,
                exclude=self.internal_cavity_nodes
            )
            if new_tree is not None:
                # if startnode specified and this gauss node is equal to it
                # then insert the gauss trace tree right after the internal
                # cavity traces
                if startnode is not None and gauss_node == startnode:
                    self.forest.insert(Ncavs, new_tree)
                else:
                    if priority_index == -1 or Ncavs + priority_index >= self.N_trees:
                        self.forest.append(new_tree)
                    else:
                        self.forest.insert(Ncavs + priority_index, new_tree)
                self.N_trees += 1

                _gather_nodes(new_tree, self.node_coverage)

            # if the opposite direction of gauss node is not in the forward propagated
            # gauss tree then we need to make a tree from gauss.opposite too
            if (
                self.symmetric or
                (
                    new_tree is not None and
                    new_tree.find_tree_at_node(gauss_node.opposite) is None
                )
            ):
                # backwards tree is not from the gauss node itself now
                # so leave is_gauss as False otherwise there would be
                # two sources from the same gauss node leading to problems
                back_new_tree = TraceTree.from_node(
                    gauss_node.opposite,
                    gauss,
                    self.symmetric,
                    exclude=self.internal_cavity_nodes
                )

                if (
                    back_new_tree is not None and
                    (back_new_tree.left is not None or back_new_tree.right is not None)
                ):
                    if startnode is not None and gauss_node == startnode:
                        self.forest.insert(Ncavs + 1, back_new_tree)
                    else:
                        if priority_index == -1 or Ncavs + priority_index >= self.N_trees:
                            self.forest.append(back_new_tree)
                        else:
                            self.forest.insert(Ncavs + priority_index, back_new_tree)

                    self.N_trees += 1

                    _gather_nodes(back_new_tree, self.node_coverage)

        for rm_tree in trees_to_remove:
            self.forest.remove(rm_tree)
            self.N_trees -= 1

        return 0

    # FIXME (sjr) This won't work for non-symmetric traces in some cases
    #             -> i.e. when there's no way to get to opposite of some
    #                node as no path leads back to it, so this will result
    #                in infinite recursion here as it attempts to make a
    #                branch to get to this node over and over
    cdef int add_beamsplitter_branch_trees(self) except -1:
        cdef:
            double node_nr, pre_node_nr
            set diff = self.find_untraversed_nodes()
            dict branch_start_nodes = {}

            TraceTree new_tree

        from finesse.components.general import InteractionType

        if not diff:
            return 0

        for node in diff:
            pre = list(self.model.optical_network.predecessors(node.full_name))
            node_nr = refractive_index(node)
            for pre_node_name in pre:
                pre_node = self.node_from_name(pre_node_name)
                pre_node_nr = refractive_index(pre_node)
                # if predecessor node is also in the set of unreachable nodes OR
                # the interaction type from pre_node -> node is a reflection and
                # the refractive indices at these ports are not the same (total
                # internal reflection) then skip it
                if (
                    pre_node in diff
                    or (
                        node.component.interaction_type(pre_node, node) == InteractionType.REFLECTION
                        and not float_eq(node_nr, pre_node_nr)
                    )
                ):
                    continue

                # otherwise we want to store the predecessor node and its associated
                # dependency in a dict to make trees from later
                branch_start_nodes[node] = pre_node, self.find_dependency_from_node(pre_node)
                break

        if not branch_start_nodes:
            raise RuntimeError(
                "Bug encountered! Could not create branch trees from "
                f"the following missed nodes: {diff}"
            )

        for node, (pre_node, dependency) in branch_start_nodes.items():
            new_tree = TraceTree.from_node(
                node,
                dependency,
                self.symmetric,
                pre_node=pre_node,
                exclude=self.node_coverage,
            )
            if new_tree is not None:
                self.forest.append(new_tree)
                self.N_trees += 1
                _gather_nodes(new_tree, self.node_coverage)

        return self.add_beamsplitter_branch_trees()

    cpdef set find_untraversed_nodes(self):
        """Finds all the optical nodes in the model which are not
        covered by the trace forest."""
        cdef:
            set nodes_traversed = set(self.node_coverage)
            set nominal_diff = set(self.model.optical_nodes).difference(nodes_traversed)
            set real_diff = set()

        if not self.symmetric:
            return nominal_diff

        for node in nominal_diff:
            if node.opposite not in nodes_traversed:
                real_diff.add(node)

        return real_diff

    cpdef object find_dependency_from_node(self, object node):
        """Finds the dependency object associated with the optical `node`.

        If no tree is found associated with this node then a `RuntimeError`
        is raised.

        Parameters
        ----------
        node : :class:`.OpticalNode`
            The node to find the dependency for.
        """
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree, found

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]

            found = tree.find_tree_at_node(node, self.symmetric)
            if found is not None:
                return found.dependency

        raise RuntimeError(
            "Bug encountered! Could not find a dependency object "
            f"associated with node {node.full_name} in the trace forest."
        )

    cpdef set gather_nodes(self):
        """Generates a set of all the optical nodes covered by the forest."""
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

            list gather = []

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]

            _gather_nodes(tree, gather)

        return set(gather)

    cdef object node_from_name(self, name):
        return self.model.network.nodes[name]["weakref"]()

    cdef TraceForest make_changing_forest(self):
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

            list changing_trees = []
            TraceForest changing_forest = TraceForest(self.model)

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]
            changing_trees.extend(tree.get_broadest_changing_subtrees())

        changing_forest.forest = changing_trees
        changing_forest.N_trees = len(changing_trees)
        changing_forest.symmetric = self.symmetric
        changing_forest.cavities = self.cavities
        changing_forest.gausses = self.gausses
        changing_forest.internal_cavity_nodes = self.internal_cavity_nodes
        changing_forest._count_source_trees()
        changing_forest.gather_changing_components()

        return changing_forest

    cpdef set gather_changing_components(self):
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]

            _gather_changing_comps(tree, self.changing_components)

        return self.changing_components

    cdef void _count_source_trees(self):
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

            Py_ssize_t source_trees = 0

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]
            if tree.is_source:
                source_trees += 1

        self.num_source_trees = source_trees

    cdef void trim(self):
        cdef:
            Py_ssize_t i, j
            TraceTree itree, jtree

            list itree_nodes = []
            set trees_to_remove = set()

            list swaps = []

        for i in range(self.N_trees):
            itree = self.forest[i]
            itree_nodes.clear()
            _gather_nodes(itree, itree_nodes)

            for j in range(i + 1, self.N_trees):
                jtree = self.forest[j]
                # jree is a cavity / gauss source ...
                if jtree.is_source and type(itree.dependency) == type(jtree.dependency):
                    # ... and starts from same node as itree
                    # ... or contains a sub-tree of itree
                    if (
                        jtree.node == itree_nodes[0]
                        or any_node_in_subtrees(jtree, itree_nodes, self.symmetric)
                    ):
                        # so don't trim anything, instead swap the tree
                        # positions so that itree trace overwrites jtree
                        # trace later on
                        swaps.append((i, j))

                else:
                    jtree.trim_at_nodes(itree_nodes, self.symmetric)

                    if not jtree.is_source:
                        if jtree.left is None and jtree.right is None:
                            trees_to_remove.add(jtree)

        for tree in trees_to_remove:
            self.forest.remove(tree)
            self.N_trees -= 1

        for i, j in swaps:
            self.forest[j], self.forest[i] = self.forest[i], self.forest[j]

    cpdef draw(self):
        """Draws the forest as a string representation.

        All the trees in the forest are sorted by their dependency and
        stored in the resultant string by these dependency sub-headings. Each
        tree also has its index (i.e. tracing priority) stored in the string
        above the drawn tree.
        """
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

            list dependencies = []

            all_trees_str = ""

        for tree_idx in range(self.N_trees):
            tree = self.forest[tree_idx]
            if tree.dependency not in dependencies:
                dependencies.append(tree.dependency)

        for dependency in dependencies:
            # Make sub-heading for each dependency, giving its name and type name
            all_trees_str += f"\nDependency: {dependency.name} [{type(dependency).__name__}]\n\n"
            for tree_idx in range(self.N_trees):
                tree = self.forest[tree_idx]
                if tree.dependency == dependency:
                    # Give the index of the tree in the forest before drawing each tree
                    # -> indicates tracing order of the tree
                    all_trees_str += (
                        f"  (Index: {tree_idx})\n" + tree.draw(left_pad="    ") + "\n\n"
                    )

        return all_trees_str

    def __str__(self):
        return self.draw()


cdef class TraceTree:
    """A binary tree data structure representing all the beam tracing
    paths from some root optical node of a model.

    Each instance of this class has a `left` and `right` sub-tree (of the
    class type) and a parent tree. These linked tree attributes can be None. If
    the tree has a left / right sub-tree then the memoryviews `left_abcd_x`,
    `left_abcd_y` etc. will be initialised from the numerical ABCD matrix from
    the tree's optical node to the next tree's optical node.

    Every sub-tree has a `dependency` attribute which is the object that the
    trace tree depends on - either a :class:`.Cavity` or a :class:`.Gauss`
    instance."""
    def __init__(self, object node, object dependency):
        self.parent = None
        self.left = None
        self.right = None

        self.dependency = dependency # the source object (a cavity or gauss)
        self.node = node # the optical node

        self.is_source = False

        # These will get set in TraceTree.initialise afterwards anyway
        self.is_x_changing = False
        self.is_y_changing = False

        self.left_abcd_x = None
        self.left_abcd_y = None
        self.right_abcd_x = None
        self.right_abcd_y = None
        self.is_left_surf_refl = False

        self.sym_left_abcd_x = None
        self.sym_left_abcd_y = None
        self.sym_right_abcd_x = None
        self.sym_right_abcd_y = None

        self.nr = refractive_index(self.node)

        self.node_id = 0
        self.opp_node_id = 0

    def __deepcopy__(self, memo):
        raise RuntimeError("TraceTree instances cannot be copied.")

    @staticmethod
    cdef TraceTree initialise(
        object node, object dependency, bint* is_dependency_changing=NULL
    ):
        cdef TraceTree tree = TraceTree(node, dependency)

        cdef bint is_dep_changing
        if is_dependency_changing == NULL:
            if dependency is None:
                is_dep_changing = False
            else:
                is_dep_changing = dependency.is_changing
        else:
            is_dep_changing = is_dependency_changing[0]

        tree.is_x_changing = is_dep_changing
        tree.is_y_changing = is_dep_changing

        return tree

    @classmethod
    def from_cavity(cls, cavity):
        """Construct a TraceTree from a cavity instance.

        The resulting tree decays to a linked list as it
        just includes the internal path of the cavity.

        Parameters
        ----------
        cavity : :class:`.Cavity`
            The cavity object.

        Returns
        -------
        tree : :class:`TraceTree`
            The tree representing the internal cavity path.
        """
        cdef:
            list path = cavity.path.nodes_only
            Py_ssize_t num_nodes = len(path)
            TraceTree parent = None
            TraceTree root

            object node

            bint cav_is_changing = cavity.is_changing

        root = TraceTree.initialise(path[0], cavity, &cav_is_changing)
        root.is_source = True
        parent = root

        cdef Py_ssize_t i
        for i in range(1, num_nodes):
            node = path[i]

            parent = parent.add_left(TraceTree.initialise(node, cavity, &cav_is_changing))

        # Add the final reflection ABCDs for last tree node back to source
        # so that round-trip ABCD can be efficiently computed from root
        parent.left_abcd_x = parent.node.component.ABCD(
            parent.node, root.node, direction='x'
        )
        parent.left_abcd_y = parent.node.component.ABCD(
            parent.node, root.node, direction='y'
        )

        # co-ordinate system transformation on reflection due
        # to rotation around vertical axis (inversion)
        parent.is_left_surf_refl = is_surface_refl(
            parent.node.component, parent.node, root.node
        )

        return root

    @classmethod
    def from_path(cls, list path):
        """Construct a TraceTree from a list of optical nodes.

        The resulting tree decays to a linked list as the path
        is 1D - no branches will occur.

        Parameters
        ----------
        path : list
            A list of optical nodes representing the node path. This
            can be obtained from a :class:`.OpticalPath` instance
            by invoking :attr:`.OpticalPath.nodes_only`.

        Returns
        -------
        tree : :class:`TraceTree`
            The tree representing the node path.
        """
        cdef:
            Py_ssize_t num_nodes = len(path)
            TraceTree parent = None
            TraceTree root

            object node

        root = TraceTree.initialise(path[0], None)
        parent = root

        cdef Py_ssize_t i
        for i in range(1, num_nodes):
            node = path[i]

            parent = parent.add_left(TraceTree.initialise(node, None))

        return root

    @classmethod
    def from_node(
        cls,
        node,
        object dependency,
        bint symmetric,
        pre_node=None,
        bint is_gauss=False,
        list exclude=None,
    ):
        """Construct a TraceTree from an optical node root.

        The resulting tree includes all optical node paths traced
        forward from `node`.

        Parameters
        ----------
        node : :class:`.OpticalNode`
            The root node.

        dependency : :class:`.Cavity` or :class:`.Gauss`
            The dependency object - i.e. what the trace sub-trees depend on.

        symmetric : bool
            Flag indicating whether the tree should be constructed assuming
            that opposite node beam parameters will be set via the reverse
            of the original node beam parameter (true indicates this will be
            the case). In practice, this means that the resultant tree will
            not include any duplicate ports.

        pre_node : :class:`.OpticalNode`, optional; default: None
            An optional node to add before the root for the root sub-tree.

        is_gauss : bool, optional; default: False
            Whether the root node is a gauss node or not.

        Returns
        -------
        tree : :class:`TraceTree`
            The tree of all paths from `node`.
        """
        cdef:
            object model = node._model

            TraceTree new_root = None
            TraceTree root = None
            TraceTree parent

            dict sub_trees = {}

            unicode n_name
            unicode nbr_name
            dict nbrsdict

            set excl = set()

            bint is_dependency_changing = dependency.is_changing

        if pre_node is not None:
            new_root = TraceTree.initialise(pre_node, dependency, &is_dependency_changing)

        if exclude is not None:
            excl = set(exclude)

        node_from_name = lambda n: model.network.nodes[n]["weakref"]()
        tree = nx.bfs_tree(model.optical_network, node.full_name)
        sub_trees = {}
        cdef Py_ssize_t i, j

        for i, (n_name, nbrsdict) in enumerate(tree.adjacency()):
            n = node_from_name(n_name)

            if n in excl or (symmetric and n.opposite in excl):
                if not i:
                    break

                continue

            excl.add(n)

            if not i:
                root = parent = TraceTree.initialise(n, dependency, &is_dependency_changing)
            else:
                parent = sub_trees.get(n_name, None)
                if parent is None:
                    continue

            for j, nbr_name in enumerate(nbrsdict.keys()):
                nbr = node_from_name(nbr_name)

                if nbr in excl or (symmetric and nbr.opposite in excl):
                    continue

                if not j:
                    sub_trees[nbr_name] = parent.add_left(
                        TraceTree.initialise(nbr, dependency, &is_dependency_changing)
                    )
                else:
                    sub_trees[nbr_name] = parent.add_right(
                        TraceTree.initialise(nbr, dependency, &is_dependency_changing)
                    )

        if root is None:
            return None

        if new_root is not None:
            new_root.add_left(root)
            new_root.is_source = is_gauss
        else:
            root.is_source = is_gauss

        return new_root or root

    cpdef TraceTree add_left(self, TraceTree sub_tree):
        """Add a left sub-tree to the tree.

        Parameters
        ----------
        sub_tree : :class:`TraceTree`
            The tree to add to the left.

        Returns
        -------
        sub_tree : :class:`TraceTree`
            The same tree that was added. This is useful for
            looping over a single branch of the tree as a parent
            tree can be set to the return of this method on each iteration.
        """
        cdef:
            object comp
            object parent_node = self.node

        self.left = sub_tree
        sub_tree.parent = self

        if parent_node.is_input:
            comp = parent_node.component
        else:
            comp = parent_node.space

        try:
            self.sym_left_abcd_x, self.left_abcd_x = comp.ABCD(
                parent_node, sub_tree.node, direction='x', retboth=True
            )
            self.sym_left_abcd_y, self.left_abcd_y = comp.ABCD(
                parent_node, sub_tree.node, direction='y', retboth=True
            )
        except TotalReflectionError:
            raise

        # co-ordinate system transformation on reflection due
        # to rotation around vertical axis (inversion)
        self.is_left_surf_refl = is_surface_refl(comp, parent_node, sub_tree.node)

        sub_tree.is_x_changing |= (
            self.sym_left_abcd_x is not None
            and is_abcd_changing(self.sym_left_abcd_x)
        )
        sub_tree.is_y_changing |= (
            self.sym_left_abcd_x is not None
            and is_abcd_changing(self.sym_left_abcd_y)
        )

        return sub_tree

    cpdef TraceTree add_right(self, TraceTree sub_tree):
        """Add a right sub-tree to the tree.

        Parameters
        ----------
        sub_tree : :class:`TraceTree`
            The tree to add to the right.

        Returns
        -------
        sub_tree : :class:`TraceTree`
            The same tree that was added. This is useful for
            looping over a single branch of the tree as a parent
            tree can be set to the return of this method on each iteration.
        """
        cdef:
            object comp
            object parent_node = self.node

        self.right = sub_tree
        sub_tree.parent = self

        if parent_node.is_input:
            comp = parent_node.component
        else:
            comp = parent_node.space

        try:
            self.sym_right_abcd_x, self.right_abcd_x = comp.ABCD(
                parent_node, sub_tree.node, direction='x', retboth=True
            )
            self.sym_right_abcd_y, self.right_abcd_y = comp.ABCD(
                parent_node, sub_tree.node, direction='y', retboth=True
            )
        except TotalReflectionError:
            raise

        sub_tree.is_x_changing |= (
            self.sym_right_abcd_x is not None
            and is_abcd_changing(self.sym_right_abcd_x)
        )
        sub_tree.is_y_changing |= (
            self.sym_right_abcd_y is not None
            and is_abcd_changing(self.sym_right_abcd_y)
        )

        return sub_tree

    cpdef bint remove_left(self):
        if self.left is None:
            return False

        self.left = None
        self.left_abcd_x = None
        self.left_abcd_y = None
        self.is_left_surf_refl = False

        return True

    cpdef bint remove_right(self):
        if self.right is None:
            return False

        self.right = None
        self.right_abcd_x = None
        self.right_abcd_y = None

        return True

    cdef void trim_at_nodes(
        self, list nodes, bint include_opposite=False
    ):
        if self.left is not None:
            if self.left.node in nodes or (include_opposite and self.left.node.opposite in nodes):
                self.remove_left()
            else:
                self.left.trim_at_nodes(nodes, include_opposite)

        if self.right is not None:
            if self.right.node in nodes or (include_opposite and self.right.node.opposite in nodes):
                self.remove_right()
            else:
                self.right.trim_at_nodes(nodes, include_opposite)

    cdef TraceTree _propagate_find_tree_at_node(
        self,
        TraceTree tree,
        object node,
        bint include_opposite
    ):
        if tree.node == node or (include_opposite and tree.node.opposite == node):
            return tree

        if tree.left is not None:
            lftree = self._propagate_find_tree_at_node(tree.left, node, include_opposite)
            if lftree is not None:
                return lftree

        if tree.right is not None:
            rftree = self._propagate_find_tree_at_node(tree.right, node, include_opposite)
            if rftree is not None:
                return rftree

        return None

    cpdef TraceTree find_tree_at_node(self, object node, bint include_opposite=False):
        return self._propagate_find_tree_at_node(self, node, include_opposite)

    @staticmethod
    cdef bint subtrees_changing(TraceTree sub_tree):
        cdef TraceTree child

        for child in (sub_tree.left, sub_tree.right):
            if child is None:
                continue

            if child.is_x_changing or child.is_y_changing:
                return True

            if TraceTree.subtrees_changing(child):
                return True

        return False

    cpdef bint is_changing(self, bint recursive=True):
        if not recursive:
            return self.is_x_changing or self.is_y_changing

        if self.is_x_changing or self.is_y_changing:
            return True

        return TraceTree.subtrees_changing(self)

    cdef list get_broadest_changing_subtrees(self):
        cdef:
            list changing_trees = []

        _gather_changing_sub_trees(self, changing_trees)
        return changing_trees

    cpdef draw(self, unicode left_pad=""):
        cdef:
            unicode first = self.node.full_name
            list lines = [left_pad + "o" + " " + first]

        _draw_tree(self, "", lines)
        treestr = f"\n{left_pad}".join(lines)

        return treestr

    def __str__(self):
        return self.draw()

cdef void _draw_tree(TraceTree tree, unicode lpad, list lines):
    cdef:
        unicode pad
        unicode branch = "├─"
        unicode pipe = "│"
        unicode end = "╰─"
        unicode dash = "─"

        TraceTree ltree = tree.left
        TraceTree rtree = tree.right

    if ltree is not None:
        s = branch + dash
        if rtree is None:
            s = end + dash
            pad = "   "
        else:
            s = branch + dash
            pad = pipe + "   "
        lines.append(lpad + s + "o" + " " + ltree.node.full_name)
        _draw_tree(ltree, lpad + pad, lines)

    if rtree is not None:
        s = end + dash
        pad = "   "
        lines.append(lpad + s + "o" + " " + rtree.node.full_name)
        _draw_tree(rtree, lpad + pad, lines)

cdef void _gather_nodes(TraceTree tree, list gather):
    gather.append(tree.node)

    if tree.left is not None:
        _gather_nodes(tree.left, gather)

    if tree.right is not None:
        _gather_nodes(tree.right, gather)

cdef void _gather_changing_sub_trees(TraceTree tree, list changing_trees):
    cdef:
        TraceTree ltree = tree.left
        TraceTree rtree = tree.right

    if tree.is_changing(recursive=False):
        changing_trees.append(tree)
        return

    if ltree is not None:
        _gather_changing_sub_trees(ltree, changing_trees)
    if rtree is not None:
        _gather_changing_sub_trees(rtree, changing_trees)

cdef void _gather_changing_comps(TraceTree tree, set changing_comps):
    cdef:
        TraceTree ltree = tree.left
        TraceTree rtree = tree.right

        object space

    if tree.is_changing(recursive=False):
        if tree.node.is_input:
            changing_comps.add(tree.node.component)
        else:
            space = tree.node.space
            if space is not None:
                changing_comps.add(space)

    if ltree is not None:
        _gather_changing_comps(ltree, changing_comps)
    if rtree is not None:
        _gather_changing_comps(rtree, changing_comps)


cpdef bint any_node_in_subtrees(TraceTree tree, list nodes, bint include_opposite=False):
    if tree.left is not None:
        if tree.left.node in nodes or (include_opposite and tree.left.node.opposite in nodes):
            return True
        else:
            return any_node_in_subtrees(tree.left, nodes, include_opposite)

    if tree.right is not None:
        if tree.right.node in nodes or (include_opposite and tree.right.node.opposite in nodes):
            return True
        else:
            return any_node_in_subtrees(tree.right, nodes, include_opposite)

    return False


cpdef bint is_abcd_changing(object[:, ::1] M):
    cdef:
        Py_ssize_t i, j
        bint is_changing

    for i in range(2):
        for j in range(2):
            is_changing = getattr(M[i][j], "is_changing", False)
            if is_changing:
                return True

    return False

cpdef double refractive_index(object port):
    cdef:
        object space = port.space
        double nr = 1.0

    if space is not None:
        nr = space.nr.eval()

    return nr


cpdef void update_rt_abcd(
    TraceTree tree,
    double[:, ::1] ABCDx,
    double[:, ::1] ABCDy
):
    cdef:
        TraceTree t = tree
        Py_ssize_t i, j

    # Reset round trip ABCD to identity
    for i in range(2):
        for j in range(2):
            if i == j:
                ABCDx[i][j] = 1.0
                ABCDy[i][j] = 1.0
            else:
                ABCDx[i][j] = 0.0
                ABCDy[i][j] = 0.0

    # Find the bottom first as round-trip matrix is
    # computed from multiplying each ABCD "upwards"
    # in the internal tree
    while t.left is not None:
        if t.left is None:
            break

        t = t.left

    while t is not None:
        abcd_multiply(ABCDx, t.left_abcd_x, out=ABCDx, m2_refl_transform=t.is_left_surf_refl)
        abcd_multiply(ABCDy, t.left_abcd_y, out=ABCDy)

        t = t.parent


def update_single_rt_abcd(
    TraceTree tree,
    double[:, ::1] ABCD,
    unicode direction
):
    cdef:
        TraceTree t = tree
        Py_ssize_t i, j
        bint is_x_plane = direction == 'x'

    # Reset round trip ABCD to identity
    for i in range(2):
        for j in range(2):
            if i == j:
                ABCD[i][j] = 1.0
            else:
                ABCD[i][j] = 0.0

    while t.left is not None:
        if t.left is None:
            break

        t = t.left

    while t is not None:
        if is_x_plane:
            abcd_multiply(ABCD, t.left_abcd_x, out=ABCD, m2_refl_transform=t.is_left_surf_refl)
        else:
            abcd_multiply(ABCD, t.left_abcd_y, out=ABCD)

        t = t.parent


def compute_composite_ABCD(list path, unicode direction, bint symbolic):
    cdef:
        TraceTree t = TraceTree.from_path(path)

        np.ndarray[double, ndim=2] M_num
        double[:, ::1] M_num_view
        np.ndarray[object, ndim=2] M_sym
        object[:, ::1] M_sym_view

        bint is_x_plane = direction == 'x'

    if symbolic:
        M_sym = np.eye(2, dtype=object)
        M_sym_view = M_sym
    else:
        M_num = np.eye(2)
        M_num_view = M_num

    while t.left is not None:
        if t.left is None:
            break

        t = t.left

    if symbolic:
        return _composite_ABCD_symbolic(t, is_x_plane)

    return _composite_ABCD_numeric(t, is_x_plane)


cdef np.ndarray[double, ndim=2] _composite_ABCD_numeric(TraceTree last_branch, bint is_x_plane):
    cdef:
        np.ndarray[double, ndim=2] M = np.eye(2)
        double[:, ::1] M_view = M

        TraceTree t = last_branch.parent

    while t is not None:
        if is_x_plane:
            abcd_multiply(
                M_view, t.left_abcd_x, out=M_view,
                m2_refl_transform=t.is_left_surf_refl,
            )
        else:
            abcd_multiply(
                M_view, t.left_abcd_y, out=M_view,
            )

        t = t.parent

    return M


cdef np.ndarray[object, ndim=2] _composite_ABCD_symbolic(TraceTree last_branch, bint is_x_plane):
    cdef:
        np.ndarray[object, ndim=2] M = np.eye(2, dtype=object)
        object[:, ::1] M_view = M

        TraceTree t = last_branch.parent

    while t is not None:
        if is_x_plane:
            sym_abcd_multiply(
                M_view, t.sym_left_abcd_x, out=M_view,
                m2_refl_transform=t.is_left_surf_refl,
            )
        else:
            sym_abcd_multiply(
                M_view, t.sym_left_abcd_y, out=M_view,
            )

        t = t.parent

    return M


def acc_gouy(
    list path, q_in, unicode direction='x', zextra=None, bint symbolic=False, bint degrees=True
):
    cdef:
        TraceTree t = TraceTree.from_path(path)
        object agouy = 0.0
        bint is_x_plane = direction == 'x'

    if t is None:
        return agouy

    q = q_in
    gouy_start_space = None
    while t is not None:
        if t.node.is_input:
            gouy_end_space = q.gouy()

            if gouy_start_space is not None:
                agouy += gouy_end_space - gouy_start_space
        else:
            gouy_start_space = q.gouy()

        if t.left is not None:
            if symbolic:
                if is_x_plane:
                    abcd = t.sym_left_abcd_x.base
                else:
                    abcd = t.sym_left_abcd_y.base
            else:
                if is_x_plane:
                    abcd = t.left_abcd_x.base
                else:
                    abcd = t.left_abcd_y.base

            q = transform_beam_param(abcd, q, t.nr, t.left.nr)

        t = t.left

    if zextra is not None:
        abcd_extra = np.array([[1, float(zextra)], [0, 1]])
        q = transform_beam_param(abcd_extra, q, 1, 1)

        agouy += q.gouy() - gouy_start_space

    if degrees:
        return np.degrees(agouy)

    return agouy


def symbolic_trace(
    list path,
    q_in,
    unicode direction='x',
):
    cdef:
        TraceTree t = TraceTree.from_path(path)
        bint is_x_plane = direction == 'x'

        np.ndarray[object, ndim=2] M = np.eye(2, dtype=object)
        object[:, ::1] M_view = M

        dict node_info = {}
        dict comp_info = {}

        dict info_at_node
        dict info_at_space
        dict info_at_comp

    q = q_in
    while t is not None:
        info_at_node = {
            "q": q,
            "ABCD": _composite_ABCD_symbolic(t, is_x_plane),
        }
        node_info[t.node] = info_at_node

        space = t.node.space
        info_at_space = comp_info.get(space, {})
        comp = t.node.component
        info_at_comp = comp_info.get(comp, {})
        if t.node.is_input:
            # Space was traversed so compute the accumulated Gouy over it
            if info_at_space:
                q1 = info_at_space["q_in"]
                q2 = q

                info_at_space["acc_gouy"] = np.degrees(q2.gouy() - q1.gouy())
            info_at_space["q_out"] = q
            info_at_comp["q_in"] = q
        else:
            info_at_space["q_in"] = q
            info_at_comp["q_out"] = q

        comp_info[space] = info_at_space
        comp_info[comp] = info_at_comp

        if t.left is not None:
            if is_x_plane:
                abcd = t.sym_left_abcd_x.base
            else:
                abcd = t.sym_left_abcd_y.base

            q = transform_beam_param(abcd, q, t.nr, t.left.nr)

        t = t.left

    total_acc_gouy = 0
    for info in comp_info.values():
        acc_gouy = info.get("acc_gouy", 0)
        total_acc_gouy += acc_gouy

    return node_info, comp_info, total_acc_gouy


cdef void propagate(TraceTree tree, dict trace, double lambda0, bint symmetric):
    cdef:
        object this_node = tree.node
        TraceTree ltree = tree.left
        TraceTree rtree = tree.right
        object left_node = None if ltree is None else ltree.node
        object right_node = None if rtree is None else rtree.node

        tuple qs1 = trace[this_node]
        complex_t qx1_value = qs1[0].q
        complex_t qy1_value = qs1[1].q

    if ltree is not None:
        qx2 = BeamParam(
            q=transform_q(tree.left_abcd_x, qx1_value, tree.nr, ltree.nr),
            wavelength=lambda0,
            nr=ltree.nr
        )
        qy2 = BeamParam(
            q=transform_q(tree.left_abcd_y, qy1_value, tree.nr, ltree.nr),
            wavelength=lambda0,
            nr=ltree.nr
        )

        trace[left_node] = qx2, qy2
        if symmetric:
            trace[left_node.opposite] = qx2.reverse(), qy2.reverse()

        propagate(ltree, trace, lambda0, symmetric)

    if rtree is not None:
        qx2 = BeamParam(
            q=transform_q(tree.right_abcd_x, qx1_value, tree.nr, rtree.nr),
            wavelength=lambda0,
            nr=rtree.nr
        )
        qy2 = BeamParam(
            q=transform_q(tree.right_abcd_y, qy1_value, tree.nr, rtree.nr),
            wavelength=lambda0,
            nr=rtree.nr
        )

        trace[right_node] = qx2, qy2
        if symmetric:
            trace[right_node.opposite] = qx2.reverse(), qy2.reverse()

        propagate(rtree, trace, lambda0, symmetric)


cdef void abcd_multiply(
    const double[:, ::1] m1,
    const double[:, ::1] m2,
    double[:, ::1] out,
    bint m2_refl_transform=False,
):
    cdef:
        double A1 = m1[0][0]
        double B1 = m1[0][1]
        double C1 = m1[1][0]
        double D1 = m1[1][1]

        double A2 = m2[0][0]
        double B2 = m2[0][1]
        double C2 = m2[1][0]
        double D2 = m2[1][1]

    if m2_refl_transform:
        A2 *= -1.0
        B2 *= -1.0
        C2 *= -1.0
        D2 *= -1.0

    out[0][0] = A1 * A2 + B1 * C2
    out[0][1] = A1 * B2 + B1 * D2
    out[1][0] = C1 * A2 + D1 * C2
    out[1][1] = C1 * B2 + D1 * D2

cdef void sym_abcd_multiply(
    object[:, ::1] m1,
    object[:, ::1] m2,
    object[:, ::1] out,
    bint m2_refl_transform=False,
):
    cdef:
        object A1 = m1[0][0]
        object B1 = m1[0][1]
        object C1 = m1[1][0]
        object D1 = m1[1][1]

        object A2 = m2[0][0]
        object B2 = m2[0][1]
        object C2 = m2[1][0]
        object D2 = m2[1][1]

    if m2_refl_transform:
        A2 *= -1.0
        B2 *= -1.0
        C2 *= -1.0
        D2 *= -1.0

    out[0][0] = A1 * A2 + B1 * C2
    out[0][1] = A1 * B2 + B1 * D2
    out[1][0] = C1 * A2 + D1 * C2
    out[1][1] = C1 * B2 + D1 * D2


def compute_fractional_power(bint symbolic, TraceTree t=None, list path=None, bint is_cavity=False):
    cdef:
        object power = 1.0 # needs to be object for symbolic power
        TraceTree root

    # TODO (sjr) Want to move these imports to module level but we are
    #            losing the war against circular dependencies right now
    from finesse.components.general import InteractionType
    from finesse.components.surface import Surface

    if t is None:
        if path is None:
            raise ValueError("Path must not be None if t is None.")

        t = TraceTree.from_path(path)

    root = t
    while t.left is not None:
        if t.node.is_input:
            comp = t.node.component
        else:
            comp = t.node.space

        if isinstance(comp, Surface):
            if comp.interaction_type(t.node, t.left.node) == InteractionType.REFLECTION:
                if symbolic:
                    power *= comp.R.ref
                else:
                    power *= comp.R.value
            else:
                if symbolic:
                    power *= comp.T.ref
                else:
                    power *= comp.T.value

        t = t.left

    # Need to do final reflection from root component if the path is a cavity
    if is_cavity:
        if symbolic:
            power *= root.node.component.R.ref
        else:
            power *= root.node.component.R.value

    return power


cdef bint is_surface_refl(comp, parent_node, sub_node):
    # TODO (sjr) Want to move these imports to module level but we are
    #            losing the war against circular dependencies right now
    from finesse.components.general import InteractionType
    from finesse.components.surface import Surface

    return (
        isinstance(comp, Surface) and
        comp.interaction_type(parent_node, sub_node) == InteractionType.REFLECTION
    )
