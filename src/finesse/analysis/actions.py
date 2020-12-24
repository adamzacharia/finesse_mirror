"""
Actions
"""

from finesse.exceptions import ParameterLocked
from finesse.solutions import BaseSolution
from finesse.analysis.runners import run_axes_scan
from finesse.solutions import ArraySolution
from finesse.parameter import Parameter

import regex as re
import logging
import textwrap
import numpy as np

LOGGER = logging.getLogger(__name__)
import weakref
import finesse
from copy import deepcopy


def get_param(model, attr):
    el, p = attr.split(".")
    return getattr(model.elements[el], p)


def get_sweep_array(start: float, stop: float, steps: int, mode="lin"):
    start = float(start)
    stop = float(stop)
    steps = int(steps)
    if steps <= 0:
        raise Exception("Steps must be greater than 0")

    if mode == "lin":
        arr = np.linspace(start, stop, steps + 1)
    else:
        arr = np.logspace(np.log10(start), np.log10(stop), steps + 1)

    return arr


class ActionWorkspace:
    def __init__(self, s_prev, model):
        self.s_prev = s_prev
        self.model = model
        self.fn_do = None


class AnalysisStepInfo(finesse.solutions.base.ParameterChangingTreeNode):
    def __init__(self, action, makes_solution=False, parameters_changing=tuple()):
        if action.name is None and makes_solution is True:
            raise Exception("A name must be supplied if an action produces a solution")
        super().__init__(action.name)
        self.action = weakref.ref(action)
        self.makes_a_solution = makes_solution
        self.empty = makes_solution
        self.parameters_changing = parameters_changing

    def __str__(self):
        def fn_name(child):
            act = child.action()
            if (
                act is not None
                and act.__class__.__name__ != child.name
                and (act.__class__.__name__ is not Action.__name__)
            ):
                return f"{child.name} - {act.__class__.__name__}"
            else:
                return child.name

        return self.draw_tree(fn_name, title="Analysis Info Tree")

    def __repr__(self):
        return f"<{self.__class__.__name__} of {self.get_path()} @ {hex(id(self))} children={len(self.children)}>"


class Action:
    def __init__(self, name=None):
        self.__name = name
        self._info = AnalysisStepInfo(self)

    def copy_info(self):
        return deepcopy(self._info)

    @property
    def name(self):
        return self.__name

    def fill_info(self, p_info):
        p_info.add(self.copy_info())

    def setup(self, s_prev, model):
        # By default simple actions should just run their 'do' method
        ws = ActionWorkspace(s_prev, model)
        ws.fn_do = self.do
        return ws

    def run(self, model, reset_params=False):
        if model.is_built:
            raise Exception("Model is currently built")

        # Create a top level information object and pass that
        # along to all the actions so we can find out what's
        # happening
        info = AnalysisStepInfo(Action("Start"))
        self.fill_info(info)

        params = [get_param(model, pstr) for pstr in info.get_all_parameters_changing()]

        initial_param_values = {}
        for p in params:
            p.is_tunable = True
            initial_param_values[p] = p.value

        with model.built():
            try:
                s = BaseSolution(None, None)
                ws = self.setup(s, model)
                ws.fn_do(ws)
            except StopIteration:
                raise Exception("Should we reach this point? Probably unexpected")
            finally:
                for p in params:
                    p.is_tunable = False
                    if reset_params:  # Reset scanned parameters to initial values
                        # NOTE (sjr) Important to do this after switching off tunable flag
                        #            so that p.is_changing is now False -> means set_value
                        #            of GeometricParameter then updates the associated ABCD
                        #            matrices (back to initial state)
                        p.value = initial_param_values[p]

        return s

    def __str__(self):
        info = AnalysisStepInfo(Action("Start"))
        self.fill_info(info)
        return str(info)


class BeamTrace(Action):
    """Action for tracing the beam throughout an entire model."""

    def __init__(self, name, **kwargs):
        super().__init__(name)
        self.kwargs = kwargs
        self._info.makes_solution = True

    def do(self, ws):
        ws.s_prev.add(ws.model.beam_trace(solution_name=self.name, **self.kwargs))


class Scale(Action):
    """Action for scaling simulation outputs by some fixed amount.
    Included for compatibility with legacy Finesse code. New users
    should apply any desired scalings manually from Python.

    Parameters
    ----------
    detectors : dict
        A dictionary of `detector name: scaling factor` mappings.
    """

    def __init__(self, name, scales, **kwargs):
        super().__init__(name)
        self.kwargs = kwargs
        self._info.makes_solution = False
        self.scales = scales

    def do(self, ws):
        sol = ws.s_prev[-1]
        for det, fac in self.scales.items():
            sol._outputs[det][()] *= fac


class ABCD(Action):
    """Action to compute a composite ABCD matrix over a given path of a model."""

    def __init__(self, name, **kwargs):
        super().__init__(name)
        self.kwargs = kwargs
        self._info.makes_solution = True

    def do(self, ws):
        ws.s_prev.add(ws.model.ABCD(solution_name=self.name, **self.kwargs))


class StepParamNDWorkspace(ActionWorkspace):
    def __init__(self):
        pass


class StepParamND(Action):
    def __init__(self, name, *args, pre_step=None, post_step=None, on_complete=None):
        super().__init__(name)

        if len(args) % 3 != 0:
            raise Exception(
                "Arguments must be triplets of parameter, array of "
                "values to scan over, and offset to array values."
            )

        self.args = args
        self._info.parameters_changing = tuple(
            f"{p.component.name}.{p.name}" if isinstance(p, Parameter) else p
            for p in args[::3]
        )

        self.axes = tuple(np.atleast_1d(_) for _ in args[1::3])
        self.offsets = np.array(args[2::3], dtype=np.float64)
        self.out_shape = tuple(np.size(_) for _ in self.axes)
        self._info.makes_solution = True

        LOGGER.info("Scanning parameters %s", list(self._info.parameters_changing))

        self.pre_step = pre_step
        self.post_step = post_step
        self.on_complete = on_complete

    def fill_info(self, p_info):
        info = self.copy_info()
        p_info.add(info)

        if self.pre_step:
            Folder("pre_step", self.pre_step).fill_info(info)
        if self.post_step:
            Folder("post_step", self.post_step).fill_info(info)
        if self.on_complete:
            Folder("on_complete", self.on_complete).fill_info(info)

    def setup(self, s_prev, model: finesse.model.Model):
        ws = StepParamNDWorkspace()
        ws.s_prev = s_prev
        ws.model = model
        ws.info = self.copy_info()
        ws.fn_do = self.do

        ws.params = tuple(get_param(model, p) for p in self._info.parameters_changing)
        for p in ws.params:
            if not p.is_tunable:
                raise ParameterLocked(
                    f"{repr(p)} must set as tunable " "before building the simulation"
                )

        ws.carrier = model.carrier_simulation
        try:
            ws.signal = model.signal_simulation
        except AttributeError:
            ws.signal = None

        return ws

    def do(self, ws: StepParamNDWorkspace):
        ws.sol = ArraySolution(
            self.name, ws.s_prev, ws.model, self.out_shape, self.axes, ws.params
        )

        if self.pre_step:
            ws.pre_step = Folder("pre_step", self.pre_step).setup(ws.sol, ws.model)
        else:
            ws.pre_step = None

        if self.post_step:
            ws.post_step = Folder("post_step", self.post_step).setup(ws.sol, ws.model)
        else:
            ws.post_step = None

        # Now we loop over the actual simulation and run each point
        run_axes_scan(
            ws.carrier,
            ws.signal,
            self.axes,
            ws.params,
            self.offsets,
            self.out_shape,
            ws.sol,
            ws.pre_step,
            ws.post_step,
        )

        if self.on_complete:
            ws = Folder("on_complete", self.on_complete).setup(ws.sol, ws.model)
            ws.fn_do(ws)


class Noxaxis(StepParamND):
    def __init__(self, *, name="noxaxis", **kwargs):
        super().__init__(name, **kwargs)


class XNaxis(StepParamND):
    def __init__(
        self, name, *args, pre_step=None, post_step=None, on_complete=None,
    ):
        if len(args) % 6 != 0:
            raise Exception(
                "XNaxis arguments must come in groups of six: parameter, mode, start, stop, steps, offset"
            )

        self.N = len(args) // 6

        if self.N == 0:
            raise Exception("XNaxis requires at least one axis to be specified")

        self.__set_args = args
        new_args = []

        for i in range(0, len(args), 6):
            new_args.append(args[i + 0])
            new_args.append(
                get_sweep_array(args[i + 2], args[i + 3], args[i + 4], args[i + 1])
            )
            new_args.append(args[i + 5])

        super().__init__(
            name,
            *new_args,
            pre_step=pre_step,
            post_step=post_step,
            on_complete=on_complete,
        )

    def setup(self, s_prev, model):
        # If the model has locks, set them up to happen on the
        # pre-step of StepParamND action
        if len(model.locks) > 0:
            self.pre_step = RunLocks(*model.locks)

        return super().setup(s_prev, model)

    def do(self, ws: StepParamNDWorkspace):
        model = ws.model.deepcopy()

        params = (
            get_param(model, pstr) for pstr in ws.info.get_all_parameters_changing()
        )

        for p in params:
            p.is_tunable = True

        with model.built():
            super().do(ws)

        for p in params:
            p.is_tunable = False

    def __getattr__(self, key):
        res = re.match("(parameter|mode|start|stop|steps|offset)([0-9]*)", key)
        if res is None:
            super().__getattribute__(key)
        else:
            grp = res.groups()
            N = 1 if grp[1] == "" else int(grp[1])
            if N == 0:
                raise Exception("Specify an axes greater than 0")
            if N > self.N:
                raise Exception(f"This xaxis does not have {N} axes")
            idx = 6 * (N - 1)
            if grp[0] == "parameter":
                return self.__set_args[idx + 0]
            elif grp[0] == "mode":
                return self.__set_args[idx + 1]
            elif grp[0] == "start":
                return self.__set_args[idx + 2]
            elif grp[0] == "stop":
                return self.__set_args[idx + 3]
            elif grp[0] == "steps":
                return self.__set_args[idx + 4]
            elif grp[0] == "offset":
                return self.__set_args[idx + 5]


class Xaxis(XNaxis):
    """Scans a parameter between two points for a number of steps.

    Parameters
    ----------
    param : :class:`.Parameter`
        Parameter of component to scan.
    mode : str
        'lin' or 'log' for linear or logarithmic step sizes.
    start, stop : float
        Start and end values of the scan.
    steps : int
        Number of steps between start and end.
    offset : float, optional
        Offset to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.
    name : str, optional
        Name used for storage of the results; defaults to "xaxis".
    """

    def __init__(
        self,
        parameter,
        mode,
        start,
        stop,
        steps,
        *,
        offset=False,
        pre_step=None,
        post_step=None,
        on_complete=None,
        name="xaxis",
    ):
        super().__init__(
            name,
            parameter,
            mode,
            start,
            stop,
            steps,
            offset,
            pre_step=pre_step,
            post_step=post_step,
            on_complete=on_complete,
        )


class X2axis(XNaxis):
    def __init__(
        self,
        parameter1,
        mode1,
        start1,
        stop1,
        steps1,
        parameter2,
        mode2,
        start2,
        stop2,
        steps2,
        *,
        offset1=False,
        offset2=False,
        pre_step=None,
        post_step=None,
        on_complete=None,
        name="x2axis",
    ):
        super().__init__(
            name,
            parameter1,
            mode1,
            start1,
            stop1,
            steps1,
            offset1,
            parameter2,
            mode2,
            start2,
            stop2,
            steps2,
            offset2,
            pre_step=pre_step,
            post_step=post_step,
            on_complete=on_complete,
        )


class X3axis(XNaxis):
    def __init__(
        self,
        parameter1,
        mode1,
        start1,
        stop1,
        steps1,
        parameter2,
        mode2,
        start2,
        stop2,
        steps2,
        parameter3,
        mode3,
        start3,
        stop3,
        steps3,
        *,
        offset1=False,
        offset2=False,
        offset3=False,
        pre_step=None,
        post_step=None,
        on_complete=None,
        name="x3axis",
    ):
        super().__init__(
            name,
            parameter1,
            mode1,
            start1,
            stop1,
            steps1,
            offset1,
            parameter2,
            mode2,
            start2,
            stop2,
            steps2,
            offset2,
            parameter3,
            mode3,
            start3,
            stop3,
            steps3,
            offset3,
            pre_step=pre_step,
            post_step=post_step,
            on_complete=on_complete,
        )


class Serial(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def fill_info(self, p_info):
        info = self.copy_info()
        p_info.add(info)
        p_info = info
        for arg in self.args:
            arg.fill_info(p_info)
            if len(p_info.children) == 0:
                raise Exception("Analysis information object should have been made")

    def setup(self, s_prev, model):
        ws = ActionWorkspace(s_prev, model)
        ws.wss = []
        ws.fn_do = self.do
        curr_children = len(ws.s_prev.children)
        # Here we get workspaces for each of the
        # actions we need to run
        for arg in self.args:
            ws.wss.append(arg.setup(s_prev, model))
            if len(ws.s_prev.children) > curr_children:
                # If a solution was made and added as a child in the previous coroutine
                # then that becomes the next solution in the serial chain
                s_prev = ws.s_prev.children[-1]
        return ws

    def do(self, ws):
        for _ in ws.wss:
            _.fn_do(_)


class Folder(Action):
    def __init__(self, name, action):
        super().__init__(name)
        self.action = action
        self.folder = None

    def fill_info(self, p_info):
        info = self.copy_info()
        p_info.add(info)
        self.action.fill_info(info)
        self.folder = None

    def setup(self, s_prev, model):
        ws = ActionWorkspace(s_prev, model)
        ws.folder = BaseSolution(self.name, ws.s_prev)
        ws.action_ws = self.action.setup(ws.folder, model)
        ws.fn_do = self.do
        return ws

    def do(self, ws):
        ws.action_ws.fn_do(ws.action_ws)


class Plot(Action):
    def __init__(self, *args, **kwargs):
        super().__init__(self.__class__.__name__)
        self.args = args
        self.kwargs = kwargs

    def do(self, s_prev, model):
        while type(s_prev) is BaseSolution:
            s_prev = s_prev.parent

        if s_prev is not None and hasattr(s_prev, "plot"):
            s_prev.plot()
        else:
            print(f"No plot method found in {s_prev}")


class Printer(Action):
    def __init__(self):
        super().__init__(self.__class__.__name__,)

    def do(self, ws):
        s_prev, model = ws.s_prev, ws.model
        print(s_prev, model)


class PrintModel(Action):
    def __init__(self):
        super().__init__(self.__class__.__name__)

    def do(self, ws):
        print(ws.model)


class PrintSolution(Action):
    def __init__(self):
        super().__init__(self.__class__.__name__)

    def do(self, ws):
        print(ws.s_prev)


class PrintAttr(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def do(self, ws):
        print(*(f"{_}={ws.model.reduce_get_attr(_)}" for _ in self.args))


class ReprAttr(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def do(self, ws):
        print(*(f"{_}={repr(ws.model.reduce_get_attr(_))}" for _ in self.args))


class Parallel(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def fill_info(self, p_info):
        info = self.copy_info()
        p_info.add(info)

        for arg in self.args:
            arg.fill_info(info)

        # probe each parallel path and get what parameters will
        # be changing
        self.params_changing = (
            child.get_all_parameters_changing() for child in info.children
        )

    def do(self, s_prev, MODEL):
        for arg, pc in zip(self.args, self.params_changing):
            model = deepcopy(MODEL)

            params = (get_param(model, pstr) for pstr in pc)

            for p in params:
                p.is_tunable = True

            with model.built():
                arg.do(s_prev, model)

            for p in params:
                p.is_tunable = False


class Debug(Action):
    def __init__(self, name="Debug"):
        super().__init__(name)
        self.cancel = False

    def do(self, s_prev, model):
        if not self.cancel:
            from IPython.terminal.embed import InteractiveShellEmbed

            banner = textwrap.dedent(
                f"""
            ---- Finesse Debugging
            Instance          : {self.name}
            Previous solution : s_prev
            Current model     : model
            Current carrier   : carrier
            Current signal    : signal

            To stop future debug calls set : self.cancel = True
            To continue analyis            : exit
            """
            )
            self.shell = InteractiveShellEmbed(banner1=banner)
            self.shell()


class RunLocksWorkspace(ActionWorkspace):
    pass


class RunLocks(Action):
    def __init__(self, *locks, name="run_locks", max_iterations=10000):
        super().__init__(name)
        # Here we setup what this type of action will do
        self.locks = tuple(l.name for l in locks)
        self.num_locks = len(self.locks)
        self.max_iterations = max_iterations
        self._info.makes_a_solution = False
        self._info.empty = True
        self._info.parameters_changing = tuple(l.feedback.full_name for l in locks)

    def fill_info(self, p_info):
        p_info.add(self.copy_info())

    def setup(self, s_prev, model: finesse.model.Model):
        ws = RunLocksWorkspace(s_prev, model)
        ws.locks = tuple(model.elements[l] for l in self.locks)
        ws.det_ws = [None,] * self.num_locks

        for i, l in enumerate(ws.locks):
            for j, d in enumerate(model.detectors):
                if l.error_signal.name == d.name:
                    ws.det_ws[i] = model._detector_workspaces[j]

        if any(_ is None for _ in ws.det_ws):
            raise Exception("Could not find detector workspaces for all locks")

        ws.info = self.copy_info()
        ws.s_prev = s_prev
        ws.sim = model.carrier_simulation
        ws.fn_do = do_lock
        ws.params = tuple(get_param(model, p) for p in self._info.parameters_changing)
        ws.max_iterations = self.max_iterations

        for p in ws.params:
            if not p.is_tunable:
                raise ParameterLocked(
                    f"{repr(p)} must set as tunable " "before building the simulation"
                )
        return ws


def do_lock(ws: RunLocksWorkspace):
    recompute = True
    iters = 0
    while recompute and iters < ws.max_iterations:
        iters += 1
        ws.sim.run(True)
        recompute = False
        for i, dws in enumerate(ws.det_ws):
            acc = ws.locks[i].accuracy
            res = dws.get_output()

            if not (-acc <= res <= acc):
                # We'll need to recompute the carrier sim
                recompute = True
                gain = ws.locks[i].gain
                ws.locks[i].feedback.value += gain * res

    if recompute is True:
        raise Exception("Locks failed")
