import logging

# from finesse.simulations.base import BaseSimulation

# LOGGER = logging.getLogger(__name__)


# # TODO (sjr) Don't really know what to call this
# class AccessSimulation(BaseSimulation):
#     """Simulation for probing properties of the interferometer
#     configuration which require no matrix solving.
#     """

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs, needs_matrix=False)

#     def __enter__(self):
#         self._initialise()

#         return self

#     def __exit__(self, type_, value, traceback):
#         self._unbuild()

#     def run(self, *args, **kwargs):
#         for ews in self.variable_workspaces:
#             ews.update_parameter_values()

#         for ws in self.workspaces:
#             ws.update_parameter_values()

#         return self.modal_update()
