from finesse.solutions import BaseSolution
from finesse.analysis.runners import run_axes_scan
from finesse.solutions import ArraySolution
from finesse.element import ParameterLocked, Parameter
import numpy as np
import regex as re
from finesse import _CONFIG

import logging
import textwrap

LOGGER = logging.getLogger(__name__)
import weakref
import finesse
from copy import deepcopy


def get_param(model, attr):
    el, p = attr.split(".")
    return getattr(model.elements[el], p)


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


def get_sweep_array(start, stop, steps, mode="lin"):
    if mode == "lin":
        arr = np.linspace(start, stop, steps + 1)
    else:
        arr = np.logspace(np.log10(start), np.log10(stop), steps + 1)

    return arr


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

    def run(self, model):
        if model.is_built:
            raise Exception("Model is currently built")

        # Create a top level information object and pass that
        # along to all the actions so we can find out what's
        # happening
        info = AnalysisStepInfo(Action("Start"))
        self.fill_info(info)

        params = (get_param(model, pstr) for pstr in info.get_all_parameters_changing())

        for p in params:
            p.is_tunable = True

        with model.built():
            try:
                s = BaseSolution(None, None)
                self.do(s, model)

            except StopIteration:
                raise Exception("Should we reach this point? Probably unexpected")
            finally:
                for p in params:
                    p.is_tunable = False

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

    def do(self, s_prev, model):
        s_prev.add(model.beam_trace(solution_name=self.name, **self.kwargs))


class UtilityTrace(Action):
    """Action for performing a utility beam trace on a pre-defined path of a model."""

    def __init__(self, name, q_in, **kwargs):
        super().__init__(name)
        self.q_in = q_in
        self.kwargs = kwargs
        self._info.makes_solution = True

    def do(self, s_prev, model):
        s_prev.add(
            model.utility_trace(self.q_in, solution_name=self.name, **self.kwargs)
        )


class ABCD(Action):
    """Action to compute a composite ABCD matrix over a given path of a model."""

    def __init__(self, name, **kwargs):
        super().__init__(name)
        self.kwargs = kwargs
        self._info.makes_solution = True

    def do(self, s_prev, model):
        s_prev.add(model.ABCD(solution_name=self.name, **self.kwargs))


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
            f"{p.component.name}.{p.name}" if type(p) is Parameter else p
            for p in args[::3]
        )

        self.axes = tuple(np.atleast_1d(_) for _ in args[1::3])
        self.offsets = args[2::3]
        self.out_shape = tuple(np.size(_) for _ in self.axes)
        self._info.makes_solution = True

        LOGGER.info("Scanning parameters %s", list(self._info.parameters_changing))

        if pre_step is not None:
            self.folder_pre_step = IncrementingFolder("pre", pre_step)
            # self.folder_pre_step.fill_info(self._info)
        else:
            self.folder_pre_step = None

        if post_step is not None:
            self.folder_post_step = IncrementingFolder("post", post_step)
            # self.folder_post_step.fill_info(self._info)
        else:
            self.folder_post_step = None

        if on_complete:
            self.folder_on_complete = Folder("on_complete", on_complete)
            # self.folder_on_complete.fill_info(self._info)
        else:
            self.folder_on_complete = None

    @property
    def pre_step(self):
        if self.folder_pre_step is not None:
            return self.folder_pre_step.action

    @property
    def post_step(self):
        if self.folder_post_step is not None:
            return self.folder_post_step.action

    @property
    def on_complete(self):
        if self.folder_on_complete is not None:
            return self.folder_on_complete.action

    def fill_info(self, p_info):
        info = self.copy_info()
        p_info.add(info)

        if self.folder_pre_step:
            self.folder_pre_step.fill_info(info)
        if self.folder_post_step:
            self.folder_post_step.fill_info(info)
        if self.folder_on_complete:
            self.folder_on_complete.fill_info(info)

    def do(self, s_prev, model: finesse.model.Model):
        params = tuple(get_param(model, p) for p in self._info.parameters_changing)
        assert model.is_built

        if len(params) > 0:
            for p in params:
                if not p.is_tunable:
                    raise ParameterLocked(
                        f"{repr(p)} must set as tunable "
                        "before building the simulation"
                    )

        carrier = model.carrier_simulation

        try:
            signal = model.signal_simulation
        except AttributeError:
            signal = None

        s = ArraySolution(self.name, s_prev, model, self.out_shape)

        for lock in model.locks:
            # TODO this needs to be moved somewhere other than here
            lock.feedback_param.is_tunable = True

        locksteps = _CONFIG["locks"].getint("locksteps")

        for i, (value, param) in enumerate(zip(self.axes, params)):
            setattr(s, f"x{i+1}", value)
            # TODO : This needs to be changed to a param string rather than a parameter reference
            setattr(s, f"p{i+1}", param)

        # Now we loop over the actual simulation and run each point
        run_axes_scan(
            carrier,
            signal,
            self.axes,
            params,
            self.offsets,
            self.out_shape,
            model.locks,
            model.cavities,
            s,
            locksteps,
            self.folder_pre_step,
            self.folder_post_step,
        )

        if self.folder_on_complete:
            self.folder_on_complete.do(s, model)


# class Deepcopy(Action):
#     def __init__(self, action):
#         super().__init__()
#         self.action = action

#     def fill_info(self, p_info):
#         self.action.fill_info(p_info)

#     def do(self, s_prev, model):
#         self.action.do(s_prev, deepcopy(model))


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

    def do(self, s_prev, model):
        model = model.deepcopy()

        params = (
            get_param(model, pstr) for pstr in self._info.get_all_parameters_changing()
        )

        for p in params:
            p.is_tunable = True

        with model.built():
            super().do(s_prev, model)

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
    param : :class:`.ModelParameter`
        Parameter of component to scan.
    mode : str
        'lin' or 'log' for linear or logarithmic step sizes.
    start, stop : float
        Start and end values of the scan.
    steps : int
        Number of steps between start and end.
    offset : float, optional
        Offset to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.

    Other Parameters
    ----------------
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
            pre_step=None,
            post_step=None,
            on_complete=None,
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
            pre_step=None,
            post_step=None,
            on_complete=None,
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

    def do(self, s_prev, model):
        curr_children = len(s_prev.children)
        for arg in self.args:
            arg.do(s_prev, model)
            if len(s_prev.children) > curr_children:
                # If a solution was made and added as a child in the previous coroutine
                # then that becomes the next solution in the serial chain
                s_prev = s_prev.children[-1]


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

    def do(self, s_prev, model):
        if self.folder is None:
            self.folder = BaseSolution(self.name, s_prev)

        self.action.do(self.folder, model)


class IncrementingFolder(Folder):
    def do(self, s_prev, model):
        if self.folder is None:
            self.i = 0
            self.folder = BaseSolution(self.name, s_prev)

        folderi = BaseSolution(str(self.i), self.folder)
        self.action.do(folderi, model)
        self.i += 1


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

    def do(self, s_prev, model):
        print(s_prev, model)


class PrintModel(Action):
    def __init__(self):
        super().__init__(self.__class__.__name__)

    def do(self, s_prev, model):
        print(model)


class PrintSolution(Action):
    def __init__(self):
        super().__init__(self.__class__.__name__)

    def do(self, s_prev, model):
        print(s_prev)


class PrintAttr(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def do(self, s_prev, model):
        print(*(f"{_}={model.reduce_get_attr(_)}" for _ in self.args))


class ReprAttr(Action):
    def __init__(self, *args):
        super().__init__(self.__class__.__name__)
        self.args = args

    def do(self, s_prev, model):
        print(*(f"{_}={repr(model.reduce_get_attr(_))}" for _ in self.args))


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
