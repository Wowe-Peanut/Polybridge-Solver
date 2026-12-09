import time
from dataclasses import dataclass

import numpy as np

from problem import build_plane_problem
from prolongation import build_prolongation
from simp import evaluate_design

RESPONSE_LABELS = {
	"energy_norm": "energy norm [sqrt(J)]",
	"l2_norm": "L2 norm [m^2]",
}
ERROR_LABELS = {
	"energy_norm": "energy-norm error [sqrt(J)]",
	"l2_norm": "L2-norm error [m^2]",
}
RESPONSE_NAMES = tuple(RESPONSE_LABELS)


@dataclass
class ConvergenceResult:
	element_sizes_m: np.ndarray
	n_dofs: np.ndarray
	solve_times_s: np.ndarray
	responses: dict				# name -> (n_meshes,) values
	assessments: dict			# name -> dict from assess_convergence / assess_vector_convergence
	density_source: str


def build_source_density(source, valid_region, coarsest_size_m, simp_settings, uniform_density, random_seed, stage1_density, stage1_size_m):
	"""Density field on the coarsest study mesh. Finer meshes copy each coarse cell into factor x factor children,
	so every mesh solves the identical piecewise-constant problem."""
	cells_x = int(round((valid_region.x_max_m - valid_region.x_min_m) / coarsest_size_m))
	cells_y = int(round((valid_region.y_max_m - valid_region.y_min_m) / coarsest_size_m))

	if source == "uniform":
		return np.full((cells_y, cells_x), uniform_density), coarsest_size_m
	if source == "random":
		rng = np.random.default_rng(random_seed)
		return rng.uniform(simp_settings.min_density, 1.0, (cells_y, cells_x)), coarsest_size_m
	if source == "stage1":
		if stage1_density is None:
			raise ValueError("CONVERGENCE_DENSITY_SOURCE = 'stage1' needs RUN_TOPOP = True")
		return stage1_density, stage1_size_m
	raise ValueError(f"Unknown density source '{source}'")


def prolongate_density(source_density, source_size_m, target_size_m):
	factor = source_size_m / target_size_m
	if abs(factor - round(factor)) > 1e-9 or round(factor) < 1:
		raise ValueError(f"Element size {target_size_m} m is not a nested refinement of {source_size_m} m")
	factor = int(round(factor))
	return np.kron(source_density, np.ones((factor, factor)))


def is_multiple(value, size):
	ratio = value / size
	return abs(ratio - round(ratio)) < 1e-6


def check_study_is_nested(anchor_positions_m, road_chains, problem_settings, coarsest_size_m):
	"""Physical features that snap to the lattice must be resolved identically on every mesh in the study."""
	for name, value in (("JOINT_TIE_RADIUS_M", problem_settings.joint_tie_radius_m),
						("ANCHOR_FIXED_RADIUS_M", problem_settings.anchor_fixed_radius_m),
						("ROAD_THICKNESS_M", problem_settings.road_thickness_m)):
		if not is_multiple(value, coarsest_size_m):
			raise ValueError(
				f"{name} = {value} m is not a multiple of the coarsest study element size {coarsest_size_m} m, "
				f"so it is only resolved on the finer meshes and the study would compare different problems.")

	positions_m = np.vstack([anchor_positions_m] + [chain.joint_positions_m for chain in road_chains])
	if not np.all([is_multiple(value, coarsest_size_m) for value in positions_m.ravel()]):
		print(f"  WARNING: some anchors or road joints are not on the {coarsest_size_m} m lattice; "
			f"their position error changes with h and will pollute the convergence rate.")


def refinement_ratio(element_sizes_m):
	ratio = element_sizes_m[-3] / element_sizes_m[-2]
	return ratio, bool(np.isclose(ratio, element_sizes_m[-2] / element_sizes_m[-1]))


def empty_assessment(n_meshes):
	return dict(
		relative_changes = np.full(n_meshes - 1, np.nan),
		monotone = False,
		observed_order = np.nan,
		extrapolated_value = np.nan,
		finest_error_estimate = np.nan,
		errors = np.full(n_meshes, np.nan),
		converged = False,
	)


def assess_energy_convergence(compliances, element_sizes_m, tolerance):
	"""On nested meshes Galerkin orthogonality gives ||u_h||_E^2 = compliance and ||u_fine - u_coarse||_E^2 = the
	compliance difference, so the energy-norm error against the exact solution is sqrt(limit compliance - compliance).
	The reported order is that of the energy-norm error (half the order of the compliance error)."""
	compliances = np.asarray(compliances, dtype=float)
	assessment = empty_assessment(len(compliances))

	gaps = np.diff(compliances)
	if np.any(gaps <= 0):
		return assessment

	energy_norms = np.sqrt(compliances)
	differences = np.sqrt(gaps)
	assessment["relative_changes"] = differences / energy_norms[1:]
	assessment["monotone"] = bool(np.all(np.diff(differences) < 0))

	ratio, constant_ratio = refinement_ratio(element_sizes_m)
	if assessment["monotone"] and constant_ratio:
		order = np.log(differences[-2] / differences[-1]) / np.log(ratio)
		compliance_limit = compliances[-1] + gaps[-1] / (ratio ** (2 * order) - 1)
		errors = np.sqrt(np.maximum(compliance_limit - compliances, 0))
		assessment.update(
			observed_order = order,
			extrapolated_value = np.sqrt(compliance_limit),
			finest_error_estimate = errors[-1] / np.sqrt(compliance_limit),
			errors = errors)

	assessment["converged"] = bool(assessment["monotone"] and assessment["relative_changes"][-1] < tolerance)
	return assessment


def assess_field_convergence(fields, norm_of, element_sizes_m, tolerance):
	"""Fields all live on the finest mesh. The order comes from the norms of successive differences of the three
	finest meshes, the limit is a Richardson extrapolation of the field itself, and each error is ||field - limit||."""
	fields = list(fields)
	assessment = empty_assessment(len(fields))

	norms = np.array([norm_of(field) for field in fields])
	differences = np.array([norm_of(fine - coarse) for coarse, fine in zip(fields[:-1], fields[1:])])
	assessment["relative_changes"] = differences / norms[1:]
	assessment["monotone"] = bool(np.all(np.diff(differences) < 0))

	ratio, constant_ratio = refinement_ratio(element_sizes_m)
	if assessment["monotone"] and constant_ratio:
		order = np.log(differences[-2] / differences[-1]) / np.log(ratio)
		extrapolated = fields[-1] + (fields[-1] - fields[-2]) / (ratio ** order - 1)
		errors = np.array([norm_of(field - extrapolated) for field in fields])
		assessment.update(
			observed_order = order,
			extrapolated_value = norm_of(extrapolated),
			finest_error_estimate = errors[-1] / norm_of(extrapolated),
			errors = errors)

	assessment["converged"] = bool(assessment["monotone"] and assessment["relative_changes"][-1] < tolerance)
	return assessment


def run_h_refinement_study(level, road_chains, anchor_positions_m, valid_region, problem_settings, simp_settings,
							element_sizes_m, density_source, source_density, source_size_m, tolerance):
	element_sizes_m = np.sort(np.asarray(element_sizes_m, dtype=float))[::-1]	# coarse to fine
	if len(element_sizes_m) < 3:
		raise ValueError("Need at least three meshes for a convergence study")
	check_study_is_nested(anchor_positions_m, road_chains, problem_settings, element_sizes_m[0])

	meshes, displacement_fields = [], []
	n_dofs, solve_times_s, compliances, own_l2_norms = [], [], [], []

	print(f"  {'h [m]':>8} {'dofs':>9} {RESPONSE_LABELS['energy_norm']:>22} {RESPONSE_LABELS['l2_norm']:>16} {'time [s]':>9}")
	for element_size_m in element_sizes_m:
		problem = build_plane_problem(level, road_chains, anchor_positions_m, valid_region, element_size_m, problem_settings)
		density = prolongate_density(source_density, source_size_m, element_size_m)

		start = time.perf_counter()
		evaluation = evaluate_design(problem, density, simp_settings, with_sensitivity=False)
		elapsed_s = time.perf_counter() - start

		meshes.append(problem.mesh)
		displacement_fields.append(evaluation.displacements)
		n_dofs.append(problem.mesh.n_dofs)
		solve_times_s.append(elapsed_s)
		compliances.append(evaluation.compliance)
		own_l2_norms.append(np.sqrt(problem.model.squared_l2_norm(evaluation.displacements)))
		print(f"  {element_size_m:8.5f} {n_dofs[-1]:9d} {np.sqrt(compliances[-1]):22.6f} {own_l2_norms[-1]:16.6f} {elapsed_s:9.2f}")

	# Every solution is moved exactly onto the finest mesh, where norms of differences and of the error are computed
	finest_model = problem.model
	norm_of = lambda field: np.sqrt(finest_model.squared_l2_norm(field))

	fields_on_finest_mesh = []
	for mesh, field, own_l2_norm in zip(meshes, displacement_fields, own_l2_norms):
		if mesh is not meshes[-1]:
			field = build_prolongation(mesh, meshes[-1]) @ field
		if not np.isclose(norm_of(field), own_l2_norm, rtol=1e-8):
			raise ValueError("Prolongation changed the L2 norm, so the meshes are not nested")
		fields_on_finest_mesh.append(field)

	responses = {
		"energy_norm": np.sqrt(compliances),
		"l2_norm": np.array(own_l2_norms),
	}
	assessments = {
		"energy_norm": assess_energy_convergence(compliances, element_sizes_m, tolerance),
		"l2_norm": assess_field_convergence(fields_on_finest_mesh, norm_of, element_sizes_m, tolerance),
	}
	return ConvergenceResult(element_sizes_m, np.array(n_dofs), np.array(solve_times_s), responses, assessments, density_source)


def print_convergence_summary(result, tolerance):
	for name, assessment in result.assessments.items():
		print(f"\n  {RESPONSE_LABELS[name]}")
		print(f"    ||u_fine - u_coarse|| / ||u_fine|| between successive meshes: {np.array2string(assessment['relative_changes'], precision=4)}")
		print(f"    monotone: {assessment['monotone']}   observed order of the error: {assessment['observed_order']:.3f}")
		print(f"    Richardson limit: {assessment['extrapolated_value']:.6g}"
			f"   finest-mesh error ||u - u_h|| / ||u||: {100 * assessment['finest_error_estimate']:.3f} %")
		print(f"    converged (monotone and last relative change < {100 * tolerance:.1f} %): {assessment['converged']}")

	print_error_table(result)


def print_error_table(result):
	energy = result.assessments["energy_norm"]
	l2 = result.assessments["l2_norm"]

	def percent(assessment, index):
		return 100 * assessment["errors"][index] / assessment["extrapolated_value"]

	print(f"\n  Error against the Richardson limit")
	print(f"  {'h [m]':>8} {'dofs':>9} {'energy err [sqrt(J)]':>21} {'energy err [%]':>15} {'L2 err [m^2]':>14} {'L2 err [%]':>11}")
	for index, (element_size_m, dofs) in enumerate(zip(result.element_sizes_m, result.n_dofs)):
		print(f"  {element_size_m:8.5f} {dofs:9d} {energy['errors'][index]:21.6f} {percent(energy, index):15.3f}"
			f" {l2['errors'][index]:14.6f} {percent(l2, index):11.3f}")