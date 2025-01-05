import finesse
import numpy as np
import finesse.components
import finesse.element
import finesse.thermal.hello_vinet as hv
from finesse.materials import Material
from finesse.components.general import Port
from finesse.parameter import float_parameter
from finesse.utilities.maps import overlap_1D_curvature_coefficients


@float_parameter(
    "coating_radius",
    "Radius of the coating",
    units="m",
)
@float_parameter(
    "HR_absorbed_power",
    "Power absorbed by the HR coating",
    units="W",
)
@float_parameter(
    "physical_radius",
    "Radius of the coating",
    units="m",
    changeable_during_simulation=False,
)
@float_parameter(
    "thickness",
    "Physical thickness of the optic",
    units="m",
    changeable_during_simulation=False,
)
@float_parameter(
    "Rc",
    "Radius of curvature (x)",
    units="m",
)
@float_parameter(
    "f",
    "Thermal lens focal length (m)",
    units="m",
)
class HelloVinetDistortions(finesse.element.ModelElement):
    """An element that represents a thermal distortion for a high-reflectivity (HR)
    coating using the Hello-Vinet approximations. The element allows you to vary the
    absorbed power and the coating radius during a simulation. Other parameters are
    fixed during the simulation. The Hello-Vinet model is axisymmetric, so only even
    order effects and modes are correctly supported using this map. This element
    produces maps that can be used by other components in the model. Each map is a
    functional map that depends on the parameters of this element.

    Parameters
    ----------
    name : str
        The name of the thermal map element.
    HR_port : Port
        The high-reflectivity port associated with the thermal map.
    substrate_material : Material
        The material of the substrate.
    coating_radius : float
        The radius of the coating.
    physical_radius : float
        The physical radius of the element.
    thickness : float
        The thickness of the element.
    remove_quadratic : bool
        Remove the quadratic term from the deformation (default is True).
    put_curvatures : bool
        If True then take quadratic component of the deformation and set them to
        the curvatures of this element (default is True).
    put_focal_length : bool
        If True then take quadratic component of the thermal lens and set them to
        the focal length of this element (default is True).
    N_x : int, optional
        The number of points in the x-direction (default is 200).
    N_y : int, optional
        The number of points in the y-direction (default is 201).

    Attributes
    ----------
    material : :class:`finesse.material.Material`
        The material of the substrate.
    HR_port : Port
        The high-reflectivity port associated with the thermal map.
    thermal_lens: finesse.components.Lens
        The thermal lens object to add deformations to
    component : Component
        The component associated with the HR port.
    thickness : float
        The thickness of the element.
    physical_radius : float
        The physical radius of the element.
    coating_radius : float
        The radius of the coating.
    HR_absorbed_power : float
        The absorbed power at the high-reflectivity coating.
    parameter_dependencies : set
        The set of parameters that the map depends on.

    Notes
    -----
    This element wraps up the lower level Hello-Vinet implementation in
    finesse.thermal.hello_vinet as a Map object and provide model parameters as
    an element that the user can more easily interact with.
    """

    def __init__(
        self,
        name: str,
        HR_port: Port,
        lens: finesse.components.Lens,
        substrate_material: Material,
        coating_radius: float,
        physical_radius: float,
        thickness: float,
        remove_quadratic: bool = True,
        put_curvatures: bool = True,
        *,
        N_x=200,
        N_y=201,
    ):
        finesse.element.ModelElement.__init__(self, name)
        self.material = substrate_material
        self.HR_port = HR_port
        self.component = HR_port.component
        self.lens = lens
        self.thickness = thickness
        self.physical_radius = physical_radius
        self.coating_radius = coating_radius
        self.HR_absorbed_power = 0
        self.remove_quadratic = remove_quadratic
        self.put_curvatures = put_curvatures

        self._x = np.linspace(-physical_radius, +physical_radius, N_x)
        self._y = np.linspace(-physical_radius, +physical_radius, N_y)
        self._X, self._Y = np.meshgrid(self._x, self._y)
        self._R = np.sqrt(self._X**2 + self._Y**2)
        self.Rc = np.inf
        self.f = np.inf

        self.component.Rcx = 2 / (2 / self.component.Rcx + 2 / (self.Rc.ref))
        self.component.Rcy = 2 / (2 / self.component.Rcy + 2 / (self.Rc.ref))
        self.component.surface_map = self.HR_surface_map()

        if lens is not None:
            self.lens.OPD_map = self.thermal_lens_map()
            self.lens.f = 1 / (1 / self.lens.f + 1 / (self.f.ref))

    def _get_workspace(self, sim):
        if np.any(sim.model.homs % 2):
            raise ValueError("Only even modes are supported")
        return None

    def HR_surface_map(self):
        """This method creates a high-reflectivity surface map using the
        `finesse.knm.Map` class. The map is generated based on the x and y coordinates,
        the surface data, and the aperture amplitude. Additionally, the map is set to
        update when the parameters `HR_absorbed_power` and `coating_radius` change.

        Returns
        -------
        finesse.knm.Map
            The generated high-reflectivity surface map.
        """
        smap = finesse.knm.Map(
            self._x,
            self._y,
            opd=self.HR_surface,
            amplitude=self.aperture,
        )
        # Ensure that the map updates when the parameters change
        smap.parameter_dependencies.add(self.HR_absorbed_power)
        smap.parameter_dependencies.add(self.coating_radius)
        return smap

    def thermal_lens_map(self):
        """This method creates a optical path difference map using the `finesse.knm.Map`
        class. The map is generated based on the x and y coordinates, the surface data,
        and the aperture amplitude. Additionally, the map is set to update when the
        parameters `HR_absorbed_power` and `coating_radius` change.

        Returns
        -------
        finesse.knm.Map
            The generated thermal lens map.
        """
        smap = finesse.knm.Map(
            self._x,
            self._y,
            opd=self.thermal_lens,
            amplitude=self.aperture,
        )
        # Ensure that the map updates when the parameters change
        smap.parameter_dependencies.add(self.HR_absorbed_power)
        smap.parameter_dependencies.add(self.coating_radius)
        return smap

    def aperture(self, model=None):
        """Generate an aperture mask based on the coating radius.

        Parameters
        ----------
        model : optional
            The model to be used. If provided, it must be the same as `self._model`.

        Returns
        -------
        numpy.ndarray
            A binary mask array where elements within the coating radius
            are 1, and elements outside are 0.

        Raises
        ------
        AssertionError
            If the provided model is not the same as `self._model`.
        """
        assert model is not None and model is self._model
        aperture = np.ones_like(self._R)
        aperture[self._R > float(self.coating_radius)] = 0
        return aperture

    def thermal_lens(self, model=None):
        assert model is not None and model is self._model
        W_coat, _ = hv.thermal_lenses_HG00(
            self._x,
            self.physical_radius,
            self.thickness,
            self.HR_port.i.qx.w,
            self.material,
        )
        deformation = float(self.HR_absorbed_power) * W_coat
        a = overlap_1D_curvature_coefficients(self._x, deformation, self.HR_port.i.qx.w)
        if a == 0 or not self.put_curvatures:
            self.f = np.inf
        else:
            self.f = 1 / (2 * a)

        # Remove the quadratic term from the deformation
        if self.remove_quadratic:
            deformation -= a * self._x**2

        return np.interp(
            self._R,
            self._x,
            deformation,
            left=0,
            right=0,
        )

    def HR_surface(self, model=None):
        """Calculate the surface deformation due to coating heating on the HR (High
        Reflective) surface.

        Parameters
        ----------
        model : object, optional
            The model object to be used for the calculation. If not
            provided, the default model is used.

        Returns
        -------
        float
            The interpolated surface deformation value based on the
            absorbed power on the HR surface.

        Raises
        ------
        AssertionError
            If the provided model is not the same as the internal model.
        """
        assert model is not None and model is self._model
        U_s_coat = hv.surface_deformation_coating_heating_HG00(
            self._x,
            self.physical_radius,
            self.thickness,
            self.HR_port.i.qx.w,
            self.material,
        )
        # TODO: need to check which minus sign is used here depending on the
        # port being used
        deformation = float(self.HR_absorbed_power) * -U_s_coat
        a = overlap_1D_curvature_coefficients(self._x, deformation, self.HR_port.i.qx.w)
        if a == 0 or not self.put_curvatures:
            self.Rc = np.inf
        else:
            self.Rc = 1 / (2 * a)

        # Remove the quadratic term from the deformation
        if self.remove_quadratic:
            deformation -= a * self._x**2

        return np.interp(
            self._R,
            self._x,
            deformation,
            left=0,
            right=0,
        )
