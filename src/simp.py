import time
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage

OC_BISECTION_STEPS = 60
OC_LOG10_LAMBDA_BOUNDS = (-30.0, 30.0)
GREY_BOUNDS = (0.1, 0.9)


@dataclass
class SimpSettings:
	max_steps: int
	penalty_factor: float
	penalty_cutoff: float
	min_density: float
	min_dcdp: float
	smoothing_radius_m: float
	oc_damping: float
	oc_max_change: float
	min_density_change: float
	target_volume_fraction: float


@dataclass
class SimpHistory:
	compliance: list = field(default_factory=list)
	volume_fraction: list = field(default_factory=list)
	max_density_change: list = field(default_factory=list)
	grey_fraction: list = field(default_factory=list)
	density_snapshots: list = field(default_factory=list)


@dataclass
class SimpResult:
	density: np.ndarray
	final_compliance: float
	converged: bool
	history: SimpHistory


@dataclass
class Evaluation:
	compliance: float
	compliance_per_case: np.ndarray
	displacements: np.ndarray
	sensitivity: np.ndarray = None		# dc/d(density), shape (cells_y, cells_x)


###################################
# Material interpolation
###################################

def stiffness_factor(density, penalty_factor, penalty_cutoff):
	"""Power law above the cutoff, linear below it (continuous at the cutoff) so stiffness-to-weight stays bounded in voids."""
	linear_slope = penalty_cutoff ** (penalty_factor - 1)
	return np.where(density >= penalty_cutoff, density ** penalty_factor, linear_slope * density)


def stiffness_factor_derivative(density, penalty_factor, penalty_cutoff):
	linear_slope = penalty_cutoff ** (penalty_factor - 1)
	return np.where(density >= penalty_cutoff, penalty_factor * density ** (penalty_factor - 1), linear_slope)


###################################
# Evaluation
###################################

def evaluate_design(problem, density, settings, with_sensitivity=True):
	model = problem.model
	mesh = problem.mesh
	wood_e0 = problem.settings.wood_youngs_modulus
	density_flat = density.ravel()

	factor = stiffness_factor(density_flat, settings.penalty_factor, settings.penalty_cutoff)
	displacements, forces = model.solve(wood_e0 * factor, density_flat, problem.load_cases.forces)
	compliance_per_case = np.einsum("ik,ik->k", forces, displacements)

	evaluation = Evaluation(compliance_per_case.sum(), compliance_per_case, displacements)
	if not with_sensitivity:
		return evaluation

	strain_energy_term = np.zeros(mesh.n_wood_elements)
	self_weight_term = np.zeros(mesh.n_wood_elements)
	for case in range(displacements.shape[1]):
		element_displacements = displacements[model.wood_element_dofs, case]
		strain_energy_term += np.einsum("ei,ij,ej->e", element_displacements, model.unit_stiffness, element_displacements)
		self_weight_term += element_displacements @ model.wood_cell_gravity_load

	factor_derivative = stiffness_factor_derivative(density_flat, settings.penalty_factor, settings.penalty_cutoff)
	sensitivity = (2 * model.weight_fraction_derivative() * self_weight_term
					- wood_e0 * factor_derivative * strain_energy_term)

	evaluation.sensitivity = np.where(mesh.design_cell_mask.ravel(), sensitivity, 0.0).reshape(mesh.cells_y, mesh.cells_x)
	return evaluation


###################################
# Filtering and update
###################################

def build_cone_kernel(radius_m, element_size_m):
	radius_cells = int(np.ceil(radius_m / element_size_m))
	offsets_m = np.arange(-radius_cells, radius_cells + 1) * element_size_m
	offset_x_m, offset_y_m = np.meshgrid(offsets_m, offsets_m)
	return np.maximum(0.0, radius_m - np.hypot(offset_x_m, offset_y_m))


def filter_sensitivity(sensitivity, element_volumes, kernel):
	weighted_sum = ndimage.convolve(sensitivity * element_volumes, kernel, mode="constant", cval=0.0)
	normalization = ndimage.convolve(element_volumes, kernel, mode="constant", cval=0.0)
	return weighted_sum / np.maximum(normalization, np.finfo(float).tiny)


def optimality_criteria_update(density, filtered_sensitivity, design_mask, settings):
	clamped_sensitivity = np.minimum(filtered_sensitivity, settings.min_dcdp)
	lower_bound = np.maximum(density - settings.oc_max_change, settings.min_density)
	upper_bound = np.minimum(density + settings.oc_max_change, 1.0)
	target_sum = settings.target_volume_fraction * design_mask.sum()

	def updated_density(multiplier):
		scaling = (-clamped_sensitivity / multiplier) ** settings.oc_damping
		candidate = np.clip(density * scaling, lower_bound, upper_bound)
		return np.where(design_mask, candidate, density)

	log_low, log_high = OC_LOG10_LAMBDA_BOUNDS
	for _ in range(OC_BISECTION_STEPS):
		log_mid = 0.5 * (log_low + log_high)
		if updated_density(10 ** log_mid)[design_mask].sum() > target_sum:
			log_low = log_mid
		else:
			log_high = log_mid

	return updated_density(10 ** (0.5 * (log_low + log_high)))


###################################
# Main loop
###################################

def run_simp(problem, settings, log_every=1):
	mesh = problem.mesh
	design_mask = mesh.design_cell_mask
	element_volumes = design_mask.astype(float) * mesh.element_size_m ** 2
	kernel = build_cone_kernel(settings.smoothing_radius_m, mesh.element_size_m)

	density = np.ones((mesh.cells_y, mesh.cells_x))
	density[design_mask] = settings.target_volume_fraction

	history = SimpHistory()
	history.density_snapshots.append(density.copy())
	converged = False

	for step in range(1, settings.max_steps + 1):
		step_start = time.perf_counter()
		evaluation = evaluate_design(problem, density, settings)

		filtered_sensitivity = filter_sensitivity(evaluation.sensitivity, element_volumes, kernel)
		new_density = optimality_criteria_update(density, filtered_sensitivity, design_mask, settings)

		max_density_change = np.abs(new_density - density)[design_mask].max()
		design_density = new_density[design_mask]

		history.compliance.append(evaluation.compliance)
		history.volume_fraction.append(design_density.mean())
		history.max_density_change.append(max_density_change)
		history.grey_fraction.append(np.mean((design_density > GREY_BOUNDS[0]) & (design_density < GREY_BOUNDS[1])))
		history.density_snapshots.append(new_density.copy())
		density = new_density

		if step % log_every == 0:
			print(f"  step {step:3d}  C = {evaluation.compliance:10.4f} J  vol = {history.volume_fraction[-1]:.3f}"
				f"  max d(rho) = {max_density_change:.4f}  grey = {history.grey_fraction[-1]:.2f}"
				f"  ({time.perf_counter() - step_start:.2f} s)")

		if max_density_change < settings.min_density_change:
			converged = True
			break

	final_compliance = evaluate_design(problem, density, settings, with_sensitivity=False).compliance
	return SimpResult(density, final_compliance, converged, history)
