import numpy as np

from finesse.solutions import BaseSolution, ArraySolution
from finesse.analysis.actions import Action
from finesse.utilities.text import rewrite_lines

# from finesse.exceptions import LostLock
from typing import Union, Iterable, Tuple
from finesse.parameter import Parameter
from finesse.element_workspace import TemporalQuasiStaticWorkspace
from finesse.components.general import TemporalQuasiStaticElement


class TimeQuasiStaticSolution(BaseSolution):
    outputs: ArraySolution = None
    lock_loss: bool = None
    iterations: int = None
    time: np.ndarray = None


class TimeQuasiStatic(Action):
    def __init__(
        self,
        *,
        times: Union[np.ndarray[Union[float, int]], Iterable[Union[float, int]]],
        time_variable: Parameter = None,
        lock_action: Action = None,
        other_analysis: Action = None,
        events: dict[float, Tuple[Action]] = None,
        output_all_steps: bool = True,
        show_progress: bool = False,
        name="time_quasi_static",
    ):
        super().__init__(name)
        if lock_action is not None and not isinstance(lock_action, Action):
            raise ValueError("lock_action must be an Action object")
        if other_analysis is not None and not isinstance(other_analysis, Action):
            raise ValueError("other_analysis must be an Action object")
        if not isinstance(times, (np.ndarray, list, tuple)):
            raise ValueError("times must be a numpy array, list, or tuple")
        if len(times) == 0:
            raise ValueError("times array must have non-zero length")
        if not all(isinstance(t, (float, int)) for t in times):
            raise ValueError("times array must contain only floats or integers")

        self.time_variable = time_variable
        self.input_times = times
        self.lock_action = lock_action
        self.other_analysis = other_analysis
        self.output_all_steps = output_all_steps
        self.show_progress = show_progress

        self.events = events

        if self.events is not None:
            event_keys = []
            for key in self.events.keys():
                try:
                    event_keys.append(float(key))
                except ValueError:
                    raise ValueError(f"Event times must be floats not {key}")

            for i in range(1, len(event_keys)):
                if event_keys[i] <= event_keys[i - 1]:
                    raise ValueError("Event times must be monotonically increasing")

    def check_and_run_events(self, sol, state, T):
        if self.events is not None and len(self.events) > 0:
            # Check the first event if the time is close enough then apply
            # the action to the state and pop it from the dictionary
            if np.isclose(T, next(iter(self.events.keys())), atol=1e-9):
                event_time = next(iter(self.events.keys()))
                event = self.events.pop(event_time)
                event_sol = state.apply(event)
                if event_sol:
                    sol.add(event_sol)

    def _do(self, state) -> TimeQuasiStaticSolution:
        sol = TimeQuasiStaticSolution(self.name)
        if self.events is not None and len(self.events) > 0:
            # insert all the event time steps so we don't miss them
            sol.time = np.unique(
                np.sort(
                    np.hstack(
                        (
                            self.input_times,
                            np.asarray(
                                tuple(self.events.keys()),
                            ),
                        )
                    )
                )
            )
        else:
            sol.time = self.input_times.copy()
        # then we can compute ahead of time what our time steps should be
        sol.time_steps = np.diff(sol.time)

        if self.output_all_steps:
            sol.outputs = ArraySolution("results", None, (len(sol.time) + 1,), (), ())
        else:
            sol.outputs = ArraySolution("results", None, (1,), (), ())

        sol.outputs.enable_update(state.sim.detector_workspaces)
        sol.lock_loss = False
        sol.iterations = 0
        sol.failed_steps = 0
        if self.time_variable is not None:
            self.time_variable.value = 0

        time_workspaces = [
            ws
            for ws in state.sim.workspace_name_map.values()
            if isinstance(ws, TemporalQuasiStaticWorkspace)
        ]

        if time_workspaces == []:
            raise ValueError("No time domain workspaces/elements found in the model")

        for ws in time_workspaces:
            ws.initialise(sol.time_steps[0])

        # Do an an initial lock to get the system into a good state to start with
        if self.lock_action is not None:
            lock_sol = state.apply(self.lock_action)
            if lock_sol:
                sol.add(lock_sol)

        for i, T in enumerate(sol.time[:]):
            # At the start of each time step we need to update the time variable
            if self.time_variable is not None:
                self.time_variable.value = T
            # Check if we need to run any events at this particular time
            self.check_and_run_events(sol, state, T)
            # Then update the carrier state for the time step
            state.sim.run_carrier()

            for ws in time_workspaces:
                ws.update_before_step()

            # Then update the carrier state for the time step
            if self.lock_action is not None:
                lock_sol = state.apply(self.lock_action)
                if lock_sol:
                    sol.add(lock_sol)

            if self.output_all_steps:
                # Save current state
                sol.outputs.update(sol.iterations, False)

            if self.other_analysis:
                other_sol = state.apply(self.other_analysis)
                if other_sol:
                    sol.add(other_sol)

            for ws in time_workspaces:
                if i != (len(sol.time) - 1):
                    if abs(sol.time_steps[i] - ws.time_step()) > 1e-9:
                        ws.set_time_step(sol.time_steps[i])
                ws.step_forward()

            sol.iterations += 1

            if self.show_progress:
                status = f"Time step {sol.iterations} T={T:.3f}s"
                if sol.failed_steps > 0:
                    status += f"({sol.failed_steps} failed steps)"

                rewrite_lines(
                    [status] + [ws.status() for ws in time_workspaces],
                    sol.iterations > 1,
                )

        if not self.output_all_steps:
            sol.outputs.update(0, False)

        sol.t = sol.time[:]
        return sol

    def _requests(self, model, memo, first=True):
        for element in model.elements.values():
            if isinstance(element, TemporalQuasiStaticElement):
                memo["changing_parameters"].extend(element.temporal_parameters())

        if self.time_variable is not None:
            memo["changing_parameters"].append(self.time_variable)

        if self.events is not None:
            for event in self.events.values():
                if isinstance(event, Action):
                    event._requests(model, memo)
                else:
                    for action in event:
                        action._requests(model, memo)

        if self.lock_action is not None:
            self.lock_action._requests(model, memo)
        if self.other_analysis is not None:
            self.other_analysis._requests(model, memo)
