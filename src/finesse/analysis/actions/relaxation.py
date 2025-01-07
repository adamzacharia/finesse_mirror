from finesse.solutions import BaseSolution, ArraySolution
from finesse.element_workspace import RelaxingWorkspace
from finesse.components.general import RelaxingElement
from .base import Action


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
    """

    outputs: ArraySolution = None
    lock_loss: bool = None
    iterations: int = None


class Relaxation(Action):
    def __init__(
        self,
        lock_action: Action,
        other_analysis: Action = None,
        *,
        max_iterations: int = 300,
        n_averages: int = 20,
        name="thermal_relaxation",
    ):
        super().__init__(name)
        if not isinstance(lock_action, Action):
            raise ValueError("lock_action must be an Action object")
        if other_analysis is not None and not isinstance(other_analysis, Action):
            raise ValueError("other_analysis must be an Action object")

        self.lock_action = lock_action
        self.other_analysis = other_analysis
        self.max_iterations = max_iterations
        self.n_averages = n_averages

    def _do(self, state) -> RelaxationSolution:
        sol = RelaxationSolution(self.name)
        sol.outputs = ArraySolution("results", None, (self.max_iterations,), (), ())
        sol.outputs.enable_update(state.sim.detector_workspaces)
        sol.lock_loss = False
        sol.iterations = 0

        relaxing_workspaces = [
            ws
            for ws in state.sim.workspace_name_map.values()
            if isinstance(ws, RelaxingWorkspace)
        ]

        if relaxing_workspaces == []:
            raise ValueError("No relaxing workspaces found in the model")

        for ws in relaxing_workspaces:
            ws.num_averages = self.n_averages

        sol.outputs.update(sol.iterations, False)

        while True:
            converged = [ws.converged() for ws in relaxing_workspaces]

            if all(converged) or sol.iterations > self.max_iterations:
                break
            else:
                sol.iterations += 1
                for ws in relaxing_workspaces:
                    ws.update_step()

                print(
                    sol.iterations,
                    " ".join(ws.status() for ws in relaxing_workspaces),
                    end="\r",
                )
                lock_sol = state.apply(self.lock_action)
                if lock_sol:
                    sol.add(lock_sol)

                sol.outputs.update(sol.iterations, False)

                for ws in relaxing_workspaces:
                    ws.end_step()

                if self.other_analysis:
                    other_sol = state.apply(self.other_analysis)
                    if other_sol:
                        sol.add(other_sol)
        return sol

    def _requests(self, model, memo, first=True):
        for element in model.elements.values():
            if isinstance(element, RelaxingElement):
                memo["changing_parameters"].extend(element.relaxing_parameters())

        self.lock_action._requests(model, memo)
        if self.other_analysis:
            self.other_analysis._requests(model, memo)
