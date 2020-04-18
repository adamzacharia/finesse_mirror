from finesse.tree import TreeNode
from finesse.tree cimport TreeNode

cdef class ParameterChangingTreeNode(TreeNode):
    cdef public list parameters_changing

cdef class BaseSolution(ParameterChangingTreeNode):
    pass
