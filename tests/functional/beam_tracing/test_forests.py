import finesse.tracing.ctracer as ctracer


def assert_trees_equal(t1, t2):
    # Both t1 and t2 must be None or not None.
    if t1 is None or t2 is None:
        # Nothing to test.
        return
    elif (t1 is None and t2 is not None) or (t1 is not None and t2 is None):
        assert False

    assert t1.node == t2.node, f"{t1} node {t1.node} != {t2} node {t2.node}"
    assert (
        t1.dependency == t2.dependency
    ), f"{t1} dependency {t1.dependency} != {t2} dependency {t2.dependency}"

    assert_trees_equal(t1.left, t2.left)
    assert_trees_equal(t1.right, t2.right)


##### Simple Fabry-Perot cavity tests #####


def test_fp_single_cavity_forest(model):
    """Check forest structure for simple FP cavity file with single Cavity object
    as dependency."""
    model.parse(
        """
    l L0 P=1

    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01 Rc=-10
    s CAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01 Rc=10

    cav FP ITM.p2.o
    """
    )

    model.beam_trace()

    internal_cav_tree = ctracer.TraceTree.from_cavity(model.FP)
    external_tree_out = ctracer.TraceTree.from_node(
        model.ETM.p2.o, model.FP, symmetric=True, pre_node=model.ETM.p1.i,
    )
    external_tree_back = ctracer.TraceTree.from_node(
        model.ITM.p1.o, model.FP, symmetric=True, pre_node=model.ITM.p2.i,
    )

    forest = [internal_cav_tree, external_tree_out, external_tree_back]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_fp_single_gauss_at_laser_forest(model):
    """Check forest structure for simple FP cavity file with single Gauss object,
    positioned at Laser output, as dependency."""
    model.parse(
        """
    l L0 P=1

    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01 Rc=-10
    s CAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01 Rc=10

    gauss gL0 L0.p1.o w0=1.2m z=-1.2
    """
    )

    model.beam_trace()

    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o, model.gL0, symmetric=True, is_gauss=True,
    )

    forest = [gauss_tree]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_fp_cavity_with_laser_gauss_forest__implicit_order(model):
    """Check forest structure for simple FP cavity file with Gauss object,
    positioned at Laser output, and Cavity object as dependencies. No
    tracing priorities given, using implicit ordering."""
    model.parse(
        """
    l L0 P=1

    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01 Rc=-10
    s CAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01 Rc=10

    cav FP ITM.p2.o
    gauss gL0 L0.p1.o w0=1.2m z=-1.2
    """
    )

    model.beam_trace()

    internal_cav_tree = ctracer.TraceTree.from_cavity(model.FP)
    external_tree_out = ctracer.TraceTree.from_node(
        model.ETM.p2.o, model.FP, symmetric=True, pre_node=model.ETM.p1.i,
    )
    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o,
        model.gL0,
        symmetric=True,
        is_gauss=True,
        exclude=model.FP.path.nodes_only,
    )

    forest = [internal_cav_tree, external_tree_out, gauss_tree]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_fp_cavity_with_laser_gauss_forest__explicit_order(model):
    """Check forest structure for simple FP cavity file with Gauss object,
    positioned at Laser output, and Cavity object as dependencies. Set
    Gauss object as highest priority."""
    model.parse(
        """
    l L0 P=1

    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01 Rc=-10
    s CAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01 Rc=10

    cav FP ITM.p2.o
    gauss gL0 L0.p1.o w0=1.2m z=-1.2 priority=1
    """
    )

    model.beam_trace()

    internal_cav_tree = ctracer.TraceTree.from_cavity(model.FP)
    external_tree_out = ctracer.TraceTree.from_node(
        model.ETM.p2.o, model.FP, symmetric=True, pre_node=model.ETM.p1.i,
    )
    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o,
        model.gL0,
        symmetric=True,
        is_gauss=True,
        exclude=model.FP.path.nodes_only,
    )

    forest = [internal_cav_tree, gauss_tree, external_tree_out]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


##### Michelson (no recycling) tests #####


def test_mfp_forest_xy_arm_cavities__implicit_order(model):
    """Check forest structure for Michelson with both ARM cavities. No priorities
    given so using implicit order."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    cav FPX ITMX.p2.o
    cav FPY ITMY.p2.o
    """
    )
    model.beam_trace()

    internal_Xcav_tree = ctracer.TraceTree.from_cavity(model.FPX)
    internal_Ycav_tree = ctracer.TraceTree.from_cavity(model.FPY)

    external_Xcav_out = ctracer.TraceTree.from_node(
        model.ETMX.p2.o, model.FPX, symmetric=True, pre_node=model.ETMX.p1.i,
    )
    external_Xcav_back = ctracer.TraceTree.from_node(
        model.ITMX.p1.o, model.FPX, symmetric=True, pre_node=model.ITMX.p2.i,
    )

    external_Ycav_out = ctracer.TraceTree.from_node(
        model.ETMY.p2.o, model.FPY, symmetric=True, pre_node=model.ETMY.p1.i,
    )
    external_Ycav_back = ctracer.TraceTree.from_node(
        model.ITMY.p1.o,
        model.FPY,
        symmetric=True,
        pre_node=model.ITMY.p2.i,
        exclude=[model.BS.p1.o, model.BS.p4.o],
    )

    forest = [
        internal_Xcav_tree,
        internal_Ycav_tree,
        external_Xcav_out,
        external_Xcav_back,
        external_Ycav_out,
        external_Ycav_back,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_mfp_forest_xy_arm_cavities__explicit_order(model):
    """Check forest structure for Michelson with both ARM cavities. Set YARM
    as highest priority."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    cav FPX ITMX.p2.o
    cav FPY ITMY.p2.o priority=2
    """
    )
    model.beam_trace()

    internal_Xcav_tree = ctracer.TraceTree.from_cavity(model.FPX)
    internal_Ycav_tree = ctracer.TraceTree.from_cavity(model.FPY)

    external_Xcav_out = ctracer.TraceTree.from_node(
        model.ETMX.p2.o, model.FPX, symmetric=True, pre_node=model.ETMX.p1.i,
    )
    external_Xcav_back = ctracer.TraceTree.from_node(
        model.ITMX.p1.o, model.FPX, symmetric=True, pre_node=model.ITMX.p2.i,
    )

    external_Ycav_out = ctracer.TraceTree.from_node(
        model.ETMY.p2.o, model.FPY, symmetric=True, pre_node=model.ETMY.p1.i,
    )
    external_Ycav_back = ctracer.TraceTree.from_node(
        model.ITMY.p1.o,
        model.FPY,
        symmetric=True,
        pre_node=model.ITMY.p2.i,
        exclude=[model.BS.p1.o, model.BS.p4.o],
    )

    forest = [
        internal_Ycav_tree,
        internal_Xcav_tree,
        external_Ycav_out,
        external_Ycav_back,
        external_Xcav_out,
        external_Xcav_back,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_mfp_forest_gauss_laser(model):
    """Check forest structure for Michelson with neither ARM cavity, but single
    gauss at laser output."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    gauss gL0 L0.p1.o w0=1.2m z=-1.2
    """
    )
    model.beam_trace()

    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o, model.gL0, symmetric=True, is_gauss=True,
    )
    gauss_bs_branch_tree = ctracer.TraceTree.from_node(
        model.BS.p3.i, model.gL0, symmetric=True, exclude=[model.BS.p1.o,],
    )

    forest = [
        gauss_tree,
        gauss_bs_branch_tree,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_mfp_forest_xy_arm_cavities_gauss_laser__implicit_order(model):
    """Check forest structure for Michelson with both ARM cavities and a gauss
    at the laser. No priorities given so using implicit order."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    cav FPX ITMX.p2.o
    cav FPY ITMY.p2.o
    gauss gL0 L0.p1.o w0=1.2m z=-1.2
    """
    )
    model.beam_trace()

    internal_Xcav_tree = ctracer.TraceTree.from_cavity(model.FPX)
    internal_Ycav_tree = ctracer.TraceTree.from_cavity(model.FPY)

    external_Xcav_out = ctracer.TraceTree.from_node(
        model.ETMX.p2.o, model.FPX, symmetric=True, pre_node=model.ETMX.p1.i,
    )
    external_Xcav_back = ctracer.TraceTree.from_node(
        model.ITMX.p1.o, model.FPX, symmetric=True, pre_node=model.ITMX.p2.i,
    )

    external_Ycav_out = ctracer.TraceTree.from_node(
        model.ETMY.p2.o, model.FPY, symmetric=True, pre_node=model.ETMY.p1.i,
    )
    external_Ycav_back = ctracer.TraceTree.from_node(
        model.ITMY.p1.o,
        model.FPY,
        symmetric=True,
        pre_node=model.ITMY.p2.i,
        exclude=[model.BS.p1.o, model.BS.p4.o],
    )
    gtree_exclude = model.FPX.path.nodes_only + model.FPY.path.nodes_only
    gtree_exclude += [model.BS.p2.o, model.ITMY.p1.i, model.BS.p3.o, model.ITMX.p1.i]
    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o, model.gL0, symmetric=True, is_gauss=True, exclude=gtree_exclude,
    )

    forest = [
        internal_Xcav_tree,
        internal_Ycav_tree,
        external_Xcav_out,
        external_Xcav_back,
        external_Ycav_out,
        external_Ycav_back,
        gauss_tree,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_mfp_forest_xy_arm_cavities_gauss_laser__explicit_order1(model):
    """Check forest structure for Michelson with both ARM cavities and a gauss
    at the laser. Gauss has higher priority than both cavities."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    cav FPX ITMX.p2.o
    cav FPY ITMY.p2.o
    gauss gL0 L0.p1.o w0=1.2m z=-1.2 priority=1
    """
    )
    model.beam_trace()

    internal_Xcav_tree = ctracer.TraceTree.from_cavity(model.FPX)
    internal_Ycav_tree = ctracer.TraceTree.from_cavity(model.FPY)

    external_Xcav_out = ctracer.TraceTree.from_node(
        model.ETMX.p2.o, model.FPX, symmetric=True, pre_node=model.ETMX.p1.i,
    )

    external_Ycav_out = ctracer.TraceTree.from_node(
        model.ETMY.p2.o, model.FPY, symmetric=True, pre_node=model.ETMY.p1.i,
    )

    gtree_exclude = model.FPX.path.nodes_only + model.FPY.path.nodes_only
    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o, model.gL0, symmetric=True, is_gauss=True, exclude=gtree_exclude,
    )
    gauss_bs_branch_tree = ctracer.TraceTree.from_node(
        model.BS.p3.i, model.gL0, symmetric=True, exclude=[model.BS.p1.o,],
    )

    forest = [
        internal_Xcav_tree,
        internal_Ycav_tree,
        gauss_tree,
        external_Xcav_out,
        external_Ycav_out,
        gauss_bs_branch_tree,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


def test_mfp_forest_xy_arm_cavities_gauss_laser__explicit_order2(model):
    """Check forest structure for Michelson with both ARM cavities and a gauss
    at the laser. XARM cavity has highest priority, followed by Gauss then YARM
    last as implicit."""
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=50

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580

    cav FPX ITMX.p2.o priority=2
    cav FPY ITMY.p2.o
    gauss gL0 L0.p1.o w0=1.2m z=-1.2 priority=1
    """
    )
    model.beam_trace()

    internal_Xcav_tree = ctracer.TraceTree.from_cavity(model.FPX)
    internal_Ycav_tree = ctracer.TraceTree.from_cavity(model.FPY)

    external_Xcav_out = ctracer.TraceTree.from_node(
        model.ETMX.p2.o, model.FPX, symmetric=True, pre_node=model.ETMX.p1.i,
    )
    external_Xcav_back = ctracer.TraceTree.from_node(
        model.ITMX.p1.o, model.FPX, symmetric=True, pre_node=model.ITMX.p2.i,
    )

    external_Ycav_out = ctracer.TraceTree.from_node(
        model.ETMY.p2.o, model.FPY, symmetric=True, pre_node=model.ETMY.p1.i,
    )

    gtree_exclude = model.FPX.path.nodes_only + model.FPY.path.nodes_only
    gtree_exclude += [
        model.BS.p3.o,
    ]
    gauss_tree = ctracer.TraceTree.from_node(
        model.L0.p1.o, model.gL0, symmetric=True, is_gauss=True, exclude=gtree_exclude,
    )

    forest = [
        internal_Xcav_tree,
        internal_Ycav_tree,
        external_Xcav_out,
        external_Xcav_back,
        gauss_tree,
        external_Ycav_out,
    ]

    assert len(forest) == len(model._trace_forest.forest)

    for tree, ttree in zip(forest, model._trace_forest.forest):
        assert_trees_equal(tree, ttree)


# TODO (sjr) More potential configurations but main things to focus on are:
#
# - Michelson FP (as above) with a single cav command
#   -> this will test branch trees along arm where cav command is not included
#
# - Differing gauss command locations
#   - can test this on simple files like the FP case (first in this file)
#     and MFP
#       -> i.e. add a gauss at ITM.p1.i rather than at laser for example
#
# - And more complicated files with:
#   - overlapping cavities (such as dual-recycled michelson)
#   - triangular / bow-tie cavities (i.e. IMC / OMC style)
#   - AR / HR surfaces which themselves can be beam splitters
#       -> this is a strict (and uncommon) test of branching at beam splitters
