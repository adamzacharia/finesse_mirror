import numpy as np
from collections import defaultdict

from finesse.solutions import BaseSolution, ArraySolution
from finesse.analysis.actions import Action, AnalysisState
from finesse.utilities.text import rewrite_lines

# from finesse.exceptions import LostLock
from typing import Union, Iterable, Tuple
from finesse.parameter import Parameter
from finesse.element_workspace import TemporalQuasiStaticWorkspace
from finesse.components.general import TemporalQuasiStaticElement


class TimeQuasiStaticSolution(BaseSolution):
    """A class to represent a quasi-static solution in time domain analysis.

    Attributes
    ----------
    outputs : ArraySolution, optional
        The output solution array.
    lock_loss : bool, optional
        A flag indicating whether lock loss occurred.
    iterations : int, optional
        The number of iterations performed.
    failed_steps : int, optional
        The number of failed steps during the solution process.
    t : np.ndarray, optional
        The time array for the solution.
    states : list, optional
        A list of states for each time component at times `t` that can be used
        to represent the current state of an object.
    """

    outputs: ArraySolution | None = None
    lock_loss: bool | None = None
    iterations: int | None = None
    failed_steps: int | None = None
    t: np.ndarray | None = None
    states: dict[float, Iterable] | None = None


class TimeQuasiStatic(Action):
    """Class to represent a quasi-static time domain analysis action that can be applied
    in a simulation. It progreses :class:`finesse.elements.TemporalQuasiStaticElement`s
    through time steps. The general assumption for this analysis is that the system is
    quasi-static, optical fields changes are instantaneous and reach a steady state at
    every time step. This is a somewhat simplified model of the real world, but is
    applicable for slow changing systems such as thermal drifts or slow mechanical
    motions which have a time constant signicantly larger than any optical time constant
    in the model.

    The analysis allows you to perform other actions at each time step, such as
    locking the model to keep it on a stable operating point, or to perform
    other studies such as a frequency domain analysis at each time step.

    A simple event system is provided to allow you to perform actions at
    specific time steps. The action will automatically adjust time steps so that
    events are hit exactly.

    Any event or other analysis action are stored within the main solution for
    this action, which is a :class:`.TimeQuasiStaticSolution` object.

    All detectors outputs are by default evaluated at each time step, and stored
    in the :attr:`.TimeQuasiStaticSolution.outputs` ArraySolution. If you only
    want the final output, you can set `output_all_steps` to False.

    The action will also update the time variable if one is provided, this
    accepts a :class:`finesse.parameter.Parameter` object that will be updated
    with the current time. This allows components to be time dependent, such a
    time varying laser power, or mechanical drift.

    Parameters
    ----------
    times : Union[np.ndarray[Union[float, int]], Iterable[Union[float, int]]]
        An array or iterable of time points at which the analysis will be performed.
    time_variable : Parameter, optional
        The time variable parameter, by default None.
    lock_action : Action, optional
        An action to lock during the analysis, by default None.
    other_analysis : Action, optional
        Another analysis action to perform, by default None.
    events : dict[float, Tuple[Action]], optional
        A dictionary of events with time keys and action tuples, by default None.
    output_all_steps : bool, optional
        Whether to output all steps, by default True.
    show_progress : bool, optional
        Whether to show progress during the analysis, by default False.
    name : str, optional
        The name of the action, by default "time_quasi_static".

    Notes
    -----
    Class to represent a quasi-static time domain analysis action that can be
    applied in a simulation. It progresses
    mechanical motions which have a time constant significantly larger than any
    The `_do` method performs the time quasi-static analysis by following these
    steps:

    1. Initialize the solution object and time steps.
    2. Check for events and insert event time steps if necessary.
    3. Initialize the time workspaces.
    4. Perform an initial lock to stabilize the system.
    5. Iterate through each time step:
        - Update the time variable.
        - Check and run any events at the current time.
        - Update the carrier state.
        - Update the time workspaces before the step.
        - Perform the lock action if specified.
        - Save the current state if `output_all_steps` is True.
        - Perform any other specified analysis.
        - Step forward in time for each workspace.
    6. Update the final output if `output_all_steps` is False.
    7. Return the solution object.

    Raises
    ------
    TypeError
        If `lock_action` is not an Action object.
        If `other_analysis` is not an Action object.
        If `times` is not a numpy array, list, or tuple.
        If `times` array has zero length.
        If `times` array contains non-float or non-integer values.
    ValueError
        If event times are not floats.
        If event times are not monotonically increasing.
    """

    def __init__(
        self,
        *,
        times: Union[np.ndarray[Union[float, int]], Iterable[Union[float, int]]],
        time_variable: Parameter | None = None,
        lock_action: Action | None = None,
        other_analysis: Action | None = None,
        events: dict[float, Tuple[Action]] | None = None,
        output_all_steps: bool = True,
        show_progress: bool = False,
        name="time_quasi_static",
    ):
        super().__init__(name)
        if lock_action is not None and not isinstance(lock_action, Action):
            raise TypeError("lock_action must be an Action object")
        if other_analysis is not None and not isinstance(other_analysis, Action):
            raise TypeError("other_analysis must be an Action object")
        if not isinstance(times, (np.ndarray, list, tuple)):
            raise TypeError("times must be a numpy array, list, or tuple")
        if len(times) == 0:
            raise ValueError("times array must have non-zero length")
        if not all(isinstance(t, (float, int)) for t in times):
            raise TypeError("times array must contain only floats or integers")

        self.time_variable = time_variable
        self.input_times = times
        self.lock_action = lock_action
        self.other_analysis = other_analysis
        self.output_all_steps = output_all_steps
        self.show_progress = show_progress

        if events is not None:
            self.events = events.copy()
        else:
            self.events = None

        if self.events is not None:
            event_keys = []
            for key in self.events.keys():
                try:
                    event_keys.append(float(key))
                except (ValueError, TypeError):
                    raise ValueError(f"Event times must be floats not {type(key)}")

            for i in range(1, len(event_keys)):
                if event_keys[i] <= event_keys[i - 1]:
                    raise ValueError("Event times must be monotonically increasing")

    def check_and_run_events(
        self,
        sol: TimeQuasiStaticSolution,
        state: AnalysisState,
        T: float,
    ):
        """Check and run events if the current time is close to the event time.

        Parameters
        ----------
        sol : object
            The solution object to which the event solution will be added.
        state : object
            The current state object that can apply events.
        T : float
            The current time.
        """
        if self.events is not None and len(self.events) > 0:
            # Check the first event if the time is close enough then apply
            # the action to the state and pop it from the dictionary
            event_time = next(iter(self.events.keys()))
            if np.isclose(T, event_time, atol=1e-9):
                event = self.events.pop(event_time)
                event_sol = state.apply(event)
                if event_sol:
                    sol.add(event_sol)

    def _do(self, state: AnalysisState) -> TimeQuasiStaticSolution:
        """Perform the time quasi-static analysis.

        This method computes the time quasi-static solution for the given analysis state.
        It handles the initialization of time steps, updates the state at each time step,
        and manages events and other analyses during the simulation.

        Parameters
        ----------
        state : AnalysisState
            The current state of the analysis.

        Returns
        -------
        TimeQuasiStaticSolution
            The solution of the time quasi-static analysis.

        Raises
        ------
        ValueError
            If no time domain workspaces/elements are found in the model.
        """
        sol = TimeQuasiStaticSolution(self.name)
        if self.events is not None and len(self.events) > 0:
            # insert all the event time steps so we don't miss them
            time = np.unique(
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
            time = self.input_times.copy()
        # then we can compute ahead of time what our time steps should be
        sol.time_steps = np.diff(time)

        if self.output_all_steps:
            sol.outputs = ArraySolution("results", None, (len(time) + 1,), (), ())
        else:
            sol.outputs = ArraySolution("results", None, (1,), (), ())

        sol.outputs.enable_update(state.sim.detector_workspaces)
        sol.lock_loss = False
        sol.iterations = 0
        sol.failed_steps = 0
        sol.states = defaultdict(list)
        if self.time_variable is not None:
            self.time_variable.value = time[0]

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

        for i, T in enumerate(time[:]):
            # At the start of each time step we need to update the time variable
            if self.time_variable is not None:
                self.time_variable.value = T
            # Check if we need to run any events at this particular time
            self.check_and_run_events(sol, state, T)

            for ws in time_workspaces:
                sol.states[ws.owner.name].append(ws.get_state())
                ws.update_before_step()

            # Then update the carrier state for the time step
            if self.lock_action is not None:
                lock_sol = state.apply(self.lock_action)
                if lock_sol:
                    sol.add(lock_sol)

            # Then update the carrier state for the time step
            state.sim.run_carrier()

            if self.output_all_steps:
                # Save current state
                sol.outputs.update(sol.iterations, False)

            if self.other_analysis:
                other_sol = state.apply(self.other_analysis)
                if other_sol:
                    sol.add(other_sol)

            for ws in time_workspaces:
                if i != (len(time) - 1):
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

        sol.t = time[:]
        return sol

    def _requests(self, model, memo, first=True):
        """Collects and appends changing parameters from the model elements, events,
        lock action, and other analysis into the memo dictionary.

        Parameters
        ----------
        model : object
            The model containing elements to be analyzed.
        memo : dict
            A dictionary to store the changing parameters.
        first : bool, optional
            A flag indicating if this is the first call to the method, by default True.

        Notes
        -----
        This method recursively collects changing parameters from various components
        of the model, including temporal quasi-static elements, time variables, events,
        lock actions, and other analyses.
        """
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
