from finesse.solutions import BaseSolution, ArraySolution
from finesse.element_workspace import RelaxingWorkspace
from finesse.components.general import RelaxingElement
from .base import Action
from finesse.utilities.text import rewrite_lines
from finesse.exceptions import LostLock


class RelaxationSolution(BaseSolution):
    """Represents a solution for thermal relaxation analysis,
    :class:`RelaxationSolution`.

    Attributes
    ----------
    outputs : ArraySolution
        The outputs from all detectors that are in the model at each iteration
        of the relaxation process to monitor the convergence.
    lock_loss : bool
        Indicates whether there is a lock loss in the thermal relaxation
        process.
    iterations : int
        Number of iterations performed in this relaxation process
    failed_steps : int
        Number of failed steps in the relaxation process, i.e. lost lock
    """

    outputs: ArraySolution = None
    lock_loss: bool = None
    iterations: int = None


class Relaxation(Action):
    """Performs an iterative method to relax the model into a converged state. This
    relaxation method wraps solving carrier simulations and iteratively updating
    elements that implement the :class:`RelaxingElement` interface. Each of these
    elements compute if the model has converged to a particular state and if not
    performs some update. An example of this is finding a converged steady state for
    thermal defects in a model. This process is not dissimilar to a process known as a
    lock-drag, where deformations are gradually increased until a desired state is
    reached. The relaxation method is more general put relies on performing some lock
    action at each step of the process. A additional "other" action can also be
    performed at each step to monitor or calculate additional information.

    This action returns a :class:`RelaxationSolution` object that contains the
    outputs of all detectors in the mode. These detector outputs can be
    calculated at each step or just the final step of the relaxation process.
    Outputing at each step allows the user to monitor the convergence and
    potential issues that may arise.

    Parameters
    ----------
    lock_action : Action
        The action to lock the system during each step of the relaxation
    other_analysis : Action, optional
        An additional analysis action to be performed during relaxation.
    max_iterations : int, optional
        The maximum number of iterations for the relaxation process (default is
        300).
    name : str, optional
        The name of the relaxation action (default is "thermal_relaxation").
    output_all_steps : bool, optional
        If True, the outputs of all detectors are calculated at each step of the
        relaxation process. If False, the outputs are only calculated at the final
        step (default is False)
    show_progress : bool, optional
        If True, the progress of the relaxation process is printed to the console
        (default is True).

    Raises
    ------
    ValueError
        If `lock_action` is not an instance of `Action`.
        If `other_analysis` is provided and is not an instance of `Action`.

    Methods
    -------
    _do(state)
        Perform the relaxation process on the given state.
    _requests(model, memo, first=True)
        Generate requests for the model elements that are involved in the relaxation process.
    """

    def __init__(
        self,
        lock_action: Action = None,
        other_analysis: Action = None,
        *,
        max_iterations: int = 300,
        output_all_steps: bool = False,
        show_progress: bool = True,
        name="relaxation",
    ):
        super().__init__(name)
        if lock_action is not None and not isinstance(lock_action, Action):
            raise ValueError("lock_action must be an Action object")
        if other_analysis is not None and not isinstance(other_analysis, Action):
            raise ValueError("other_analysis must be an Action object")

        self.lock_action = lock_action
        self.other_analysis = other_analysis
        self.max_iterations = max_iterations
        self.output_all_steps = output_all_steps
        self.show_progress = show_progress

    def _do(self, state) -> RelaxationSolution:
        sol = RelaxationSolution(self.name)
        # only store the
        if self.output_all_steps:
            sol.outputs = ArraySolution(
                "results", None, (self.max_iterations + 1,), (), ()
            )
        else:
            sol.outputs = ArraySolution("results", None, (1,), (), ())

        sol.outputs.enable_update(state.sim.detector_workspaces)
        sol.lock_loss = False
        sol.iterations = 0
        sol.failed_steps = 0

        relaxing_workspaces = [
            ws
            for ws in state.sim.workspace_name_map.values()
            if isinstance(ws, RelaxingWorkspace)
        ]

        if relaxing_workspaces == []:
            raise ValueError("No relaxing workspaces found in the model")

        if self.output_all_steps:
            # Save current state
            sol.outputs.update(sol.iterations, False)

        # Do intial lock for the system
        if self.lock_action is not None:
            lock_sol = state.apply(self.lock_action)
            if lock_sol:
                sol.add(lock_sol)
        else:
            state.sim.run_carrier()

        while True:
            converged = [ws.converged() for ws in relaxing_workspaces]

            if all(converged) or sol.iterations >= self.max_iterations:
                break
            else:
                sol.iterations += 1
                for ws in relaxing_workspaces:
                    ws.update_step(sol.iterations)

                if self.show_progress:
                    status = f"Relaxation step {sol.iterations}"
                    if sol.failed_steps > 0:
                        status += f"({sol.failed_steps} failed steps)"

                    rewrite_lines(
                        [status] + [ws.status() for ws in relaxing_workspaces],
                        sol.iterations > 1,
                    )

                if self.lock_action is None:
                    state.sim.run_carrier()
                else:
                    lock_sol = None
                    try:
                        lock_sol = state.apply(self.lock_action)
                        for ws in relaxing_workspaces:
                            ws.on_sucess_step()

                    except LostLock:
                        sol.failed_steps += 1

                        for ws in relaxing_workspaces:
                            ws.on_failed_step()

                        # Skip all the other analyses and such and try the next
                        # iteration
                        if sol.failed_steps > 10:
                            sol.lock_loss = True
                            break
                        continue
                    finally:
                        if lock_sol:
                            sol.add(lock_sol)

                if self.output_all_steps:
                    sol.outputs.update(sol.iterations, False)

                for ws in relaxing_workspaces:
                    ws.end_step(sol.iterations)

                if self.other_analysis:
                    other_sol = state.apply(self.other_analysis)
                    if other_sol:
                        sol.add(other_sol)

        if not self.output_all_steps:
            sol.outputs.update(0, False)

        return sol

    def _requests(self, model, memo, first=True):
        for element in model.elements.values():
            if isinstance(element, RelaxingElement):
                memo["changing_parameters"].extend(element.relaxing_parameters())

        if self.lock_action is not None:
            self.lock_action._requests(model, memo)
        if self.other_analysis:
            self.other_analysis._requests(model, memo)
