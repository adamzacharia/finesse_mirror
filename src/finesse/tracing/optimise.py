"""Optimiser for geometric properties of optical components in a model."""

from ..optimise import (
    BaseBoundModelOptimiser,
    IncoherentSumCostOptimiser,
    LinearModelParameterTarget,
    BoundedModelParameterVariable,
)


class TraceOptimiser(BaseBoundModelOptimiser, IncoherentSumCostOptimiser):
    """Model beam trace optimiser using least squares."""

    def __init__(self, model):
        super().__init__(model)

        # Perform an initial beam trace so that beam parameters are set at each node and are
        # therefore available to the user to set as free/target parameters.
        self.model.beam_trace()

    def _pre_cost(self, values):
        # Trace the model with updated values.
        self.model.beam_trace()


class BoundedSpaceLengthPair(BoundedModelParameterVariable):
    """Parameter representing the average length of a pair of spaces."""

    # TODO ssl: implement
    pass


ALL = (
    TraceOptimiser,
    LinearModelParameterTarget,
    BoundedModelParameterVariable,
)
