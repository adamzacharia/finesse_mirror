from finesse.solutions import BaseSolution
from finesse.analysis.runners import run_axes_scan
from finesse.solutions import ArraySolution

import numpy as np

from finesse import _CONFIG

import logging

LOGGER = logging.getLogger(__name__)

import finesse
import time
import asyncio
import numpy as np
from finesse.solutions import BaseSolution
from copy import deepcopy


class AnalysisStepInfo(finesse.solutions.TreeNode):
    def __init__(self, name=None, makes_solution=False, parameters_changing=tuple()):
        if name is None and makes_solution == True:
            raise Exception("A name must be supplied if a solution is produced.")
        super().__init__(name)
        self.makes_a_solution = makes_solution
        self.parameters_changing = parameters_changing


def get_sweep_array(start, stop, steps, mode="lin"):
    if mode == "lin":
        arr = np.linspace(start, stop, steps + 1)
    else:
        arr = np.logspace(np.log10(start), np.log10(stop), steps + 1)

    return arr


class Action(finesse.solutions.TreeNode):
    def __init__(self, name=None):
        super().__init__(name)
        self.info = AnalysisStepInfo()

    def fill_info(self, p_info):
        p_info.add(self.info)

    def run(self, model):
        if model.is_built:
            raise Exception("Model is currently built")

        carrier = signal = None

        try:
            # Create a top level information object and pass that
            # along to all the actions so we can find out what's
            # happening
            info = AnalysisStepInfo()
            self.fill_info(info)

            params = (
                model.reduce_get_attr(pstr)
                for pstr in info.get_all_parameters_changing()
            )

            for p in params:
                p.is_tunable = True

            sims = model.build()

            if len(sims) == 1:
                carrier, signal = sims[0], None
            elif len(sims) == 2:
                carrier, signal = sims
            else:
                raise Exception("Unexpected number of Simulation objects")

            carrier.__enter__()
            if signal is not None:
                signal.__enter__()

            s = BaseSolution(None, None)
            self.do(s, model)

        except StopIteration:
            raise Exception("Should we reach this point? Probably unexpected")

        finally:
            if carrier is not None:
                carrier.__exit__(None, None, None)
            if signal is not None:
                signal.__exit__(None, None, None)

            model.unbuild()

            for p in params:
                p.is_tunable = False

        return s


class StepParams(Action):
    def __init__(self, name, *args, pre_step=None, post_step=None, on_complete=None):
        super().__init__(name)

        if len(args) % 3 != 0:
            raise Exception(
                "Arguments must be triples of parameter, array of "
                "values to scan over, and offset to array values."
            )

        self.args = args

        self.info.parameters_changing = args[::3]
        self.axes = tuple(np.atleast_1d(_) for _ in args[1::3])
        self.offsets = args[2::3]
        self.out_shape = tuple(np.size(_) for _ in self.axes)
        self.info.makes_solution = True

        LOGGER.info("Scanning parameters %s", list(self.parameters_changing))

        if pre_step is not None:
            self.folder_pre_step = IncrementingFolder("pre", pre_step)
            self.folder_pre_step.fill_info(self.info)
        else:
            self.folder_pre_step = None

        if post_step is not None:
            self.folder_post_step = IncrementingFolder("post", post_step)
            self.folder_post_step.fill_info(self.info)
        else:
            self.folder_post_step = None

        if on_complete:
            self.folder_on_complete = Folder("on_complete", on_complete)
            self.folder_on_complete.fill_info(self.info)
        else:
            self.folder_on_complete = None

    def fill_info(self, p_info):
        p_info.add(self.info)

        if self.folder_pre_step:
            self.folder_pre_step.fill_info(self.info)
        if self.folder_post_step:
            self.folder_post_step.fill_info(self.info)
        if self.folder_on_complete:
            self.folder_on_complete.fill_info(self.info)

    def do(self, s_prev, model: finesse.model.Model):
        params = tuple(model.reduce_get_attr(p) for p in self.info.parameters_changing)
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
            raise NotImplemented()
            # TODO Surely lock can just get the sims from the
            # the model?
            lock.set_sim_handles(carrier, signal)
            # This also needs to be moved somewhere other than here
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
            s,
            locksteps,
            self.folder_pre_step,
            self.folder_post_step,
        )

        if self.folder_on_complete:
            self.folder_on_complete.do(s, model)


class Noxaxis(StepParams):
    def __init__(self, name="noxaxis"):
        super().__init__(name)


class Xaxis(StepParams):
    def __init__(
        self, parameter, start, stop, steps, mode="lin", offset=False, name="xaxis"
    ):
        super().__init__(
            name,
            f"{parameter.owner.name}.{parameter.name}",
            get_sweep_array(start, stop, steps, mode),
            offset,
        )


class X2axis(StepParams):
    def __init__(
        self,
        parameter1,
        start1,
        stop1,
        steps1,
        parameter2,
        start2,
        stop2,
        steps2,
        mode1="lin",
        offset1=False,
        mode2="lin",
        offset2=False,
        name="x2axis",
    ):
        super().__init__(
            name,
            f"{parameter1.owner.name}.{parameter1.name}",
            get_sweep_array(start1, stop1, steps1, mode1),
            offset1,
            f"{parameter2.owner.name}.{parameter2.name}",
            get_sweep_array(start2, stop2, steps2, mode2),
            offset2,
        )


class X3axis(StepParams):
    def __init__(
        self,
        parameter1,
        start1,
        stop1,
        steps1,
        parameter2,
        start2,
        stop2,
        steps2,
        parameter3,
        start3,
        stop3,
        steps3,
        mode1="lin",
        offset1=False,
        mode2="lin",
        offset2=False,
        mode3="lin",
        offset3=False,
        name="x3axis",
    ):
        super().__init__(
            name,
            f"{parameter1.owner.name}.{parameter1.name}",
            get_sweep_array(start1, stop1, steps1, mode1),
            offset1,
            f"{parameter2.owner.name}.{parameter2.name}",
            get_sweep_array(start2, stop2, steps2, mode2),
            offset2,
            f"{parameter3.owner.name}.{parameter3.name}",
            get_sweep_array(start3, stop3, steps3, mode3),
            offset3,
        )


class NamelessAction(Action):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.args = args
        self.kwargs = kwargs


class Serial(NamelessAction):
    def fill_info(self, p_info):
        for arg in self.args:
            arg.fill_info(p_info)
            if len(p_info.children) > 0:
                # If a solution was made and added as a child in the previous coroutine
                # then that becomes the next solution in the serial chain
                p_info = p_info.children[-1]

    def do(self, s_prev, model):
        for arg in self.args:
            arg.do(s_prev, model)

            if len(s_prev.children) > 0:
                # If a solution was made and added as a child in the previous coroutine
                # then that becomes the next solution in the serial chain
                s_prev = s_prev.children[-1]


class Folder(Action):
    def __init__(self, name, action):
        super().__init__(name)
        self.action = action
        self.folder = None

    def fill_info(self, p_info):
        self.action.fill_info(p_info)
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
        self.action.do(self.folder, model)
        self.i += 1


class Plot(NamelessAction):
    def do(self, s_prev, model):
        while type(s_prev) is BaseSolution:
            s_prev = s_prev.parent

        if s_prev is not None and hasattr(s_prev, "plot"):
            s_prev.plot()
        else:
            print(f"No plot method found in {s_prev}")


class Printer(NamelessAction):
    def do(self, s_prev, model):
        print(s_prev, model)


class PrintAttr(NamelessAction):
    def do(self, s_prev, model):
        print(*(f"{_}={model.reduce_get_attr(_)}" for _ in self.args))


class ReprAttr(NamelessAction):
    def do(self, s_prev, model):
        print(*(f"{_}={repr(model.reduce_get_attr(_))}" for _ in self.args))


class Parallel(NamelessAction):
    def fill_info(self, p_info):
        self.p_info = p_info
        for arg in self.args:
            arg.fill_info(p_info)

    def do(self, s_prev, MODEL):
        for arg, info in zip(self.args, self.p_info.children):
            model = deepcopy(MODEL)
            carrier = signal = None

            try:
                params = (
                    model.reduce_get_attr(pstr)
                    for pstr in info.get_all_parameters_changing()
                )

                for p in params:
                    p.is_tunable = True

                sims = model.build()

                if len(sims) == 1:
                    carrier, signal = sims[0], None
                elif len(sims) == 2:
                    carrier, signal = sims
                else:
                    raise Exception("Unexpected number of Simulation objects")

                carrier.__enter__()
                if signal is not None:
                    signal.__enter__()

                arg.do(s_prev, model)

            except StopIteration:
                raise Exception("Should we reach this point? Probably unexpected")

            finally:
                if carrier is not None:
                    carrier.__exit__(None, None, None)
                if signal is not None:
                    signal.__exit__(None, None, None)

                model.unbuild()

                for p in params:
                    p.is_tunable = False
