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


## TODO (sjr) Need to re-write these with a focus on implicit (alphabetic) and
##            explicit (priority argument) ordering tests


def test_fp_cavity_forest(model):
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


def test_fp_cavity_with_laser_gauss_forest(model):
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


def test_mfp_forest(model):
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

    modes maxtem=0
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


# TODO (sjr) Lots more potential configurations but main things to focus on are:
# - Michelson FP (as above) with cavity order changed
# - Michelson FP (as above) with gauss added at laser
#   - with no cav commands (this will test branch tree at BS AS port)
#   - with 1 cav command (and swap them around)
#   - with both cav commands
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
