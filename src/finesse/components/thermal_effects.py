import finesse
import numpy as np

import finesse.components
import finesse.element
import finesse.materials
import finesse.thermal.hello_vinet as hv

from finesse.exceptions import FinesseException
from finesse.materials import Material
from finesse.components.general import Port
from finesse.parameter import float_parameter
from finesse.utilities.maps import (
    overlap_1D_curvature_coefficients,
    overlap_1D_piston_coefficient,
)
from finesse.simulations import BaseSimulation

from finesse.components.general import RelaxingElement
from finesse.element_workspace import RelaxingWorkspace
from scipy.interpolate import RegularGridInterpolator


class HelloVinetDistortionsWorkspace(RelaxingWorkspace):
    """A workspace for handling thermal distortions using the Hello-Vinet model.

    Parameters
    ----------
    owner : object
        The owner of this workspace, typically a component in the simulation.
    sim : BaseSimulation
        The simulation instance this workspace is part of.

    Attributes
    ----------
    input_field_index : int
        The index of the input field representing the beam being absorbed.
    delta_P : float
        The change in power between steps.
    previous_P : float
        The power from the previous step.
    current_P : float
        The current power.
    N_frequencies : int
        The number of optical frequencies in the simulation.
    num_averages : int
        The number of averages for smoothing.
    convergence_status : str
        The status of the convergence process.
    absorption_convergence : float
        The convergence threshold for absorption.
    power_convergence : float
        The convergence threshold for power.

    Methods
    -------
    power()
        Calculate the power of the input field.
    status() -> str
        Get the current convergence status.
    converged() -> bool
        Check if the workspace has converged.
    update_step(step: int)
        Update the absorbed power using exponential smoothing.
    end_step(step: int)
        Finalize the step by updating the power change.
    """

    def __init__(self, owner, sim: BaseSimulation):
        super().__init__(sim, owner)
        # Get the field index that represents the beam that is being absorbed
        self.input_field_index = sim.carrier.node_id(owner.HR_port.i)
        self.delta_P = np.inf
        self.previous_P = np.inf
        self.current_P = 0
        self.N_frequencies = self.sim.carrier.optical_frequencies.size
        self.num_averages = int(self.owner.smoothing_steps)
        self.convergence_status = ""
        self.absorption_convergence = float(self.owner.absorption_convergence)
        self.power_convergence = float(self.owner.power_convergence)
        self.alpha = 1 / self.num_averages

        if self.owner.coating_absorption.value is None:
            raise FinesseException(f"coating_absorption must be set for {owner.name}")

    def power(self):
        P = 0
        carrier = self.sim.carrier
        for i in range(self.N_frequencies):
            E = np.asarray(
                carrier.node_field_vector(self.input_field_index, i)
            ) / np.sqrt(2)
            P += np.sum(E * E.conjugate())
        return P.real

    def status(self) -> str:
        return self.convergence_status

    def converged(self):
        self.current_P = float(self.power())
        target = self.current_P * float(self.owner.coating_absorption)
        error = abs(float(self.owner.HR_absorbed_power) - target) / abs(target)
        absorption_converged = error <= self.absorption_convergence
        power_converged = abs(self.delta_P) < self.power_convergence

        self.convergence_status = f"{self.owner.name}: Step differences: absorption={error*100:3.1f} > {self.absorption_convergence*100}% power={abs(self.delta_P):3.2g} > {self.power_convergence}W"
        return absorption_converged and power_converged

    def update_step(self, step: int):
        if step < self.owner.wait_steps:
            return

        # n_avg = self.num_averages
        new_value = self.current_P * float(self.owner.coating_absorption)
        # the absorbed power is updated using an exponential smoothing to
        # emulate a gradual increase in the absorbed power so that locks are
        # dragged smoothly. This somewhat emulates the physical process of
        # thermalisation in an optic.
        # See https://en.wikipedia.org/wiki/Exponential_smoothing
        self.__previous_step_value = float(self.owner.HR_absorbed_power)
        self.owner.HR_absorbed_power = (
            self.__previous_step_value * (1 - self.alpha) + new_value * self.alpha
        )

    def on_failed_step(self):
        # revert back to previous value
        self.owner.HR_absorbed_power = self.__previous_step_value
        # n_avg = self.num_averages
        self.alpha = self.alpha / self.owner.reduction_factor

    def on_sucess_step(self):
        self.alpha = self.alpha * self.owner.growth_factor

    def end_step(self, step: int):
        self.delta_P = abs(self.current_P - self.previous_P)
        self.previous_P = self.current_P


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
    "coating_absorption",
    "Fractional power absorbed by the coating",
    units="fractional",
    # validate=lambda x: 0 <= x <= 1, # TODO this should work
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
class HelloVinetDistortions(RelaxingElement):
    """An element that represents a thermal distortion for a high-reflectivity (HR)
    coating using the Hello-Vinet approximations. The element allows you to vary the
    absorbed power and the coating radius during a simulation. Other parameters are
    fixed during the simulation. The Hello-Vinet model is axisymmetric, so only even
    order effects and modes are correctly supported using this map. This element
    produces maps that can be used by other components in the model. Each map is a
    functional map that depends on the parameters of this element.

    This element will alter the focal length of lenses and the radius of
    curvature of mirror components it is targetted at. If you override these set
    values you'll need to ensure you reinclude the curvature and focal length
    parameters of this object.

    This element is a RelaxingElement and can be used with the Relaxation action
    to converge to a true steady state solution for Hello-Vinet based thermal
    defects.

    The relaxation process here uses an exponential smoothing to emulate a
    gradual thermalisation of the optic. This somewhat emulates the physical
    system. The smoothing is controlled by the `smoothing_steps` parameter,
    which is the number of steps that a step change will average to 63% of its
    value. This should be low enough to allow the system to converge quickly but
    high enough to allow the system to thermalise smoothly and locks to
    correctly follow the state and fail.

    Parameters
    ----------
    name : str
        The name of the thermal map element.
    HR_port : Port
        The high-reflectivity port associated with the thermal map. This should be the
        p1 of a mirror.
    thermal_lens: finesse.components.Lens
        The thermal lens object to add deformations to, can be None for no
        thermal lensing
    substrate_material : Material
        The material of the substrate.
    coating_absorption: float
        Fraction of incident power absorbed by the coating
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
    absorption_convergence : float, optional
        The fractional error in the absorbed power being used vs the incident
        power times the absorption that is considered converged (default 0.05,
        i.e. 5% error)
    power_convergence : float, optional
        The power change between steps that is considered converged (default
        1000).
    smoothing_steps : int, optional
        Number of steps to exponentially smooth the absorbed power over (default
        10
    wait_steps: int, optional
        The number of steps to wait before starting the updating process during
        relaxation.
    growth_factor: float, optional
        The factor to increase the smoothing factor by when the step is
        successful
    reduction_factor: float, optional
        The factor to decrease the smoothing factor by when the step is
        unsuccessful
    fixed_spot_size: float, optional
        The fixed spot size to use for the thermal lensing calculation. If not
        provided, the average of the x and y spot sizes of the input field is
        used.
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
    static : finesse.knm.Map
        The static surface map of the component, if None then no surface
        deformation is applied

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
        lens: finesse.components.Lens = None,
        substrate_material: Material = finesse.materials.FusedSilica,
        coating_absorption: float = 0.5e-6,
        coating_radius: float = 0.16,
        physical_radius: float = 0.17,
        thickness: float = 0.2,
        lens_radius: float = None,
        remove_quadratic: bool = True,
        put_curvatures: bool = True,
        put_focal_length: bool = True,
        absorption_convergence: float = 0.05,
        power_convergence: float = 1000,
        smoothing_steps: int = 10,
        wait_steps: int = 1,
        growth_factor: float = 1.2,
        reduction_factor: float = 3.0,
        fixed_spot_size: float = None,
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
        self.lens_radius = lens_radius
        self.HR_absorbed_power = 0
        self.coating_absorption = coating_absorption
        self.remove_quadratic = remove_quadratic
        self.put_curvatures = put_curvatures
        self.put_focal_length = put_focal_length
        self.absorption_convergence = absorption_convergence
        self.power_convergence = power_convergence
        self.smoothing_steps = smoothing_steps
        self.growth_factor = growth_factor
        self.reduction_factor = reduction_factor
        self.wait_steps = wait_steps

        self._x = np.linspace(-physical_radius, +physical_radius, N_x)
        self._y = np.linspace(-physical_radius, +physical_radius, N_y)
        self._X, self._Y = np.meshgrid(self._x, self._y)
        self._R = np.sqrt(self._X**2 + self._Y**2)
        self.Rc = np.inf
        self.f = np.inf
        self.fixed_spot_size = fixed_spot_size
        self.static = self.check_static(self.component)
        self.coating_aperture = self.check_aperture(self.component)
        self.component.Rcx = 2 / (2 / self.component.Rcx + 2 / (self.Rc.ref))
        self.component.Rcy = 2 / (2 / self.component.Rcy + 2 / (self.Rc.ref))
        self.component.surface_map = self.HR_surface_map()

        if lens is not None:
            self.lens_aperture = self.check_aperture(self.lens)
            self.lens.OPD_map = self.thermal_lens_map()
            self.lens.f = 1 / (1 / self.lens.f + 1 / (self.f.ref))

    def relaxing_parameters(self):
        return (self.HR_absorbed_power, self.Rc, self.f)

    def _get_workspace(self, sim):
        # if np.any(sim.model.homs % 2):
        #     raise ValueError("Only even modes are supported")
        return HelloVinetDistortionsWorkspace(self, sim)

    def check_static(self, component):
        if hasattr(component, "static"):
            static_map = component.static
            try:
                xin = component.x
                yin = component.y
            except AttributeError:
                print(f"{component.name} has no attribute x or y")
                return None
            # Interpolate static map
            interp = RegularGridInterpolator(
                (xin, yin), static_map, bounds_error=False, fill_value=0
            )
            return interp((self._X, self._Y))
        else:
            return None

    def check_aperture(self, component):
        if hasattr(component, "aperture"):
            aperture = component.aperture
            try:
                xin = component.x
                yin = component.y
            except AttributeError:
                print(f"{component.name} has no attribute x or y")
                return None
            # Interpolate aperture
            interp = RegularGridInterpolator(
                (xin, yin), aperture, bounds_error=False, fill_value=0
            )
            return interp((self._X, self._Y))
        else:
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
            amplitude=self.HR_aperture,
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
            amplitude=self.lens_aperture,
        )
        # Ensure that the map updates when the parameters change
        smap.parameter_dependencies.add(self.HR_absorbed_power)
        smap.parameter_dependencies.add(self.coating_radius)
        return smap

    def HR_aperture(self, model=None):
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
        if self.coating_aperture is None:
            aperture = np.ones_like(self._R)
            aperture[self._R > float(self.coating_radius)] = 0
        else:
            aperture = self.coating_aperture
        return aperture

    def lens_aperture(self, model=None):
        """Generate an aperture mask based on the lens radius (constarined by ESD)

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
        if self.lens_aperture is None:
            aperture = np.ones_like(self._R)
            if self.lens_radius is not None:
                aperture[self._R > float(self.lens_radius)] = 0
            else:
                aperture[self._R > float(self.coating_radius)] = 0
        else:
            aperture = self.lens_aperture
        return aperture

    def update(self):
        """Update the surface and thermal lens maps based on the current parameters.

        Returns
        -------
        HR, lens : tuple(np.ndarray, np.ndarray)
            A tuple containing the surface and thermal lens 2D data.
        """
        HR = self.HR_surface()
        if self.lens is not None:
            LENS = self.thermal_lens()
        else:
            LENS = None
        return HR, LENS

    def thermal_lens(self, model=None, sim=None):
        """Calculate the optical path difference due to coating heating on the thermal.

        Parameters
        ----------
        model : finesse.model.Model, optional
            The model object to be used for the calculation. If not provided, the
            default model is used.
        sim : finesse.simulations.BaseSimulation, optional
            The simulation object to be used for the calculation. If not
            provided, this update is called outside of a simulation

        Returns
        -------
        OPD : np.ndarray
            The interpolated optical path difference value based on the absorbed power
            on the HR surface.
        """
        if model is not None:
            assert model is self._model
        if self.fixed_spot_size is None:
            w = (self.HR_port.i.qx.w + self.HR_port.i.qy.w) / 2
        else:
            w = self.fixed_spot_size

        W_coat, _ = hv.thermal_lenses_HG00(
            self._x,
            self.physical_radius,
            self.thickness,
            w,
            self.material,
        )
        deformation = float(self.HR_absorbed_power) * W_coat
        if self.remove_quadratic:
            a = overlap_1D_curvature_coefficients(
                self._x, deformation, self.HR_port.i.qx.w
            )
            if a == 0 or not self.put_focal_length:
                self.f = np.inf
            else:
                self.f = -1 / (2 * a)
            # Remove the quadratic term from the deformation
            deformation -= a * self._x**2

        c = overlap_1D_piston_coefficient(self._x, deformation, self.HR_port.i.qx.w)
        deformation -= c

        opd = np.interp(
            self._R,
            self._x,
            deformation,
            left=0,
            right=0,
        )

        return opd

    def HR_surface(self, model=None, sim=None):
        """Calculate the surface deformation due to coating heating on the HR (High
        Reflective) surface.

        Parameters
        ----------
        model : object, optional
            The model object to be used for the calculation. If not
            provided, the default model is used.
        sim : finesse.simulations.BaseSimulation, optional
            The simulation object to be used for the calculation. If not
            provided, this update is called outside of a simulation.

        Returns
        -------
        np.ndarray
            The interpolated surface deformation value based on the
            absorbed power on the HR surface.

        Raises
        ------
        AssertionError
            If the provided model is not the same as the internal model.
        """
        if model is not None:
            assert model is self._model
        if self.fixed_spot_size is None:
            w = (self.HR_port.i.qx.w + self.HR_port.i.qy.w) / 2
        else:
            w = self.fixed_spot_size

        U_s_coat = hv.surface_deformation_coating_heating_HG00(
            self._x,
            self.physical_radius,
            self.thickness,
            w,
            self.material,
        )

        # need to flip the sign assuming the HR_port is p1
        deformation = float(self.HR_absorbed_power) * -U_s_coat
        if self.remove_quadratic:
            a = overlap_1D_curvature_coefficients(
                self._x, deformation, self.HR_port.i.qx.w
            )
            if a == 0 or not self.put_curvatures:
                self.Rc = np.inf
            else:
                self.Rc = 1 / (2 * a)

        # Remove the quadratic term from the deformation
        if self.remove_quadratic:
            deformation -= a * self._x**2

        c = overlap_1D_piston_coefficient(self._x, deformation, self.HR_port.i.qx.w)
        deformation -= c
        opd = np.interp(
            self._R,
            self._x,
            deformation,
            left=0,
            right=0,
        )
        if self.static is not None:
            opd += self.static
        return opd
