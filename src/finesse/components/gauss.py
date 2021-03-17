from ..config import config_instance
from ..parameter import Rebuild, model_parameter
from ..gaussian import BeamParam
from .trace_dependency import TraceDependency


@model_parameter(
    "w0x", "Waist size (x)", None, Rebuild.HOM, units="m", validate="_validate_w0x"
)
@model_parameter(
    "w0y", "Waist size (y)", None, Rebuild.HOM, units="m", validate="_validate_w0y"
)
@model_parameter(
    "zx", "Distance to waist (x)", None, Rebuild.HOM, units="m", validate="_validate_zx"
)
@model_parameter(
    "zy", "Distance to waist (y)", None, Rebuild.HOM, units="m", validate="_validate_zy"
)
class Gauss(TraceDependency):
    """Beam parameter at a specific node of a model.

    The following are legal initialisations of a `Gauss`
    object::

        q = Gauss('name', node, q=q) # cannot specify another parameter
        q = Gauss('name', node, qx=qx, qy=qy)
        q = Gauss('name', node, w0=w0, z=z)
        q = Gauss('name', node, w=w, Rc=Rc)
        q = Gauss('name', node, w=w, S=S)
        q = Gauss('name', node, wx=wx, Rcx=Rcx, wy=wy, Rcy=Rcy)
        q = Gauss('name', node, wx=wx, Sx=Sx, wy=wy, Sy=Sy)
        q = Gauss('name', node, w0x=wx, zx=zx, w0y=wy, zy=zy)

    See :class:`.gaussian.BeamParam` for a descriptions
    of these variables.
    """

    def __init__(self, name, node, priority=0, **kwargs):
        super().__init__(name, priority)

        self.__node = node
        wl, nr = self.__get_lambda0_nr()

        if "q" in kwargs:
            if len(kwargs) > 1:
                raise ValueError("Cannot specify both q and another parameter")

            from ..solutions.beamtrace import BeamTraceSolution

            if isinstance(kwargs["q"], BeamTraceSolution.NodeData):
                qx, qy = kwargs["q"]
            else:
                qx = qy = complex(kwargs["q"])
        elif len({"qx", "qy"} & kwargs.keys()) > 0:
            if len({"qx", "qy"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both qx and qy, or just q")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify qx, qy and another parameter")

            qx = complex(kwargs["qx"])
            qy = complex(kwargs["qy"])
        elif len({"w0", "z"} & kwargs.keys()) > 0:
            if len({"w0", "z"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w0 and z")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w0, z and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, **kwargs)
        elif len({"w", "Rc"} & kwargs.keys()) > 0:
            if len({"w", "Rc"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w and Rc")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w, Rc and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["w"], rc=kwargs["Rc"])
        elif len({"w", "S"} & kwargs.keys()) > 0:
            if len({"w", "S"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w and S")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w, S and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["w"], S=kwargs["S"])
        elif len({"wx", "Rcx", "wy", "Rcy"} & kwargs.keys()) > 0:
            if len({"wx", "Rcx", "wy", "Rcy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w[x|y], Rc[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w[x|y], Rc[x|y] and another parameter")

            qx = BeamParam(wavelength=wl, nr=nr, w=kwargs["wx"], rc=kwargs["Rcx"])
            qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["wy"], rc=kwargs["Rcy"])
        elif len({"wx", "Sx", "wy", "Sy"} & kwargs.keys()) > 0:
            if len({"wx", "Sx", "wy", "Sy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w[x|y], S[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w[x|y], S[x|y] and another parameter")

            qx = BeamParam(wavelength=wl, nr=nr, w=kwargs["wx"], S=kwargs["Sx"])
            qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["wy"], S=kwargs["Sy"])
        elif len({"w0x", "w0y", "zx", "zy"} & kwargs.keys()) > 0:
            if len({"w0x", "w0y", "zx", "zy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w0[x|y] and z[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w0[x|y], z[x|y] and another parameter")

            qx = BeamParam(w0=kwargs["w0x"], z=kwargs["zx"])
            qy = BeamParam(w0=kwargs["w0y"], z=kwargs["zy"])
        else:
            raise ValueError(
                "Invalid arguments to Gauss. Expected one of:\n"
                " - q\n"
                " - w0, z\n"
                " - w, Rc\n"
                " - w, S\n"
                " - qx, qy\n"
                " - w0x, zx, w0y, zy\n"
                " - wx, Rcx, wy, Rcy\n"
                " - wx, Sx, wy, Sy\n"
            )

        if not isinstance(qx, BeamParam):
            self.__qx = BeamParam(q=qx, wavelength=wl, nr=nr)
        else:
            self.__qx = qx

        if not isinstance(qy, BeamParam):
            self.__qy = BeamParam(q=qy, wavelength=wl, nr=nr)
        else:
            self.__qy = qy

        self._specified_params = kwargs

        self.w0x = self.__qx.w0
        self.zx = self.__qx.z
        self.w0y = self.__qy.w0
        self.zy = self.__qy.z

    def __get_lambda0_nr(self):
        if self.__node.component.has_model:
            wl = self.__node._model.lambda0

            space = self.__node.space
            if space is not None:
                nr = space.nr.value
            else:
                nr = 1.0
        else:
            wl = config_instance()["constants"].getfloat("lambda0")
            nr = 1.0

        return wl, nr

    @property
    def qx(self):
        """Tangential plane beam parameter.

        :getter: Returns the beam parameter in the tangential plane.
        :setter: Sets the beam parameter for the tangential plane.
        """
        return self.__qx

    @qx.setter
    def qx(self, value):
        if not isinstance(value, BeamParam):
            qx = complex(value)
            wl, nr = self.__get_lambda0_nr()

            qx = BeamParam(q=qx, wavelength=wl, nr=nr)
        else:
            qx = value

        self.__qx = qx

    @property
    def qy(self):
        """Sagittal plane beam parameter.

        :getter: Returns the beam parameter in the sagittal plane.
        :setter: Sets the beam parameter for the sagittal plane.
        """
        return self.__qy

    @qy.setter
    def qy(self, value):
        if not isinstance(value, BeamParam):
            qy = complex(value)
            wl, nr = self.__get_lambda0_nr()

            qy = BeamParam(q=qy, wavelength=wl, nr=nr)
        else:
            qy = value

        self.__qy = qy

    @property
    def node(self):
        """The optical node associated with the `Gauss` object.

        :getter: Returns the associated :class:`.OpticalNode` instance (read-only).
        """
        return self.__node

    @property
    def is_changing(self):
        """Whether the Gauss object is changing or not.

        This is used internally when initialising simulation states.
        """
        params = (self.w0x, self.w0y, self.zx, self.zy)
        return any(p.is_changing for p in params)

    @property
    def model_entry(self):
        if not self.has_model:
            return None

        return self._model.gauss_commands.get(self.node)

    def _validate_w0x(self, value):
        if not value > 0:
            raise ValueError("Waist size must be a positive number.")

        self.__qx.w0 = value
        return value

    def _validate_w0y(self, value):
        if not value > 0:
            raise ValueError("Waist size must be a positive number.")

        self.__qy.w0 = value
        return value

    def _validate_zx(self, value):
        self.__qx.z = value
        return value

    def _validate_zy(self, value):
        self.__qy.z = value
        return value
