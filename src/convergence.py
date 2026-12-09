import time
from dataclasses import dataclass

import numpy as np

from loads import road_top_vertical_displacement
from problem import build_plane_problem
from simp import evaluate_design

RESPONSE_LABELS = {
	"compliance_j": "compliance [J]",
	"joint_deflection_m": "joint sag [mm]",
	"midspan_deflection_m": "road sag [mm]",
}
RESPONSE_NAMES = tuple(RESPONSE_LABELS)


@dataclass
class ConvergenceResult:
	element_sizes_m: np.ndarray
	n_dofs: np.ndarray
	solve_times_s: np.ndarray
	responses: dict				# name -> (n_meshes,) values
	assessments: dict			# name -> dict from assess_convergence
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


def assess_convergence(values, element_sizes_m, tolerance):
	"""Observed order and Richardson extrapolation from the three finest meshes (needs a constant refinement ratio)."""
	values = np.asarray(values, dtype=float)
	relative_changes = np.abs(np.diff(values)) / np.abs(values[1:])
	assessment = dict(
		relative_changes = relative_changes,
		monotone = bool(np.all(np.diff(values) > 0) or np.all(np.diff(values) < 0)),
		observed_order = np.nan,
		extrapolated_value = np.nan,
		finest_error_estimate = np.nan,
	)

	ratio = element_sizes_m[-3] / element_sizes_m[-2]
	constant_ratio = np.isclose(ratio, element_sizes_m[-2] / element_sizes_m[-1])
	coarse_step = values[-2] - values[-3]
	fine_step = values[-1] - values[-2]

	if len(values) >= 3 and constant_ratio and coarse_step * fine_step > 0:
		order = np.log(coarse_step / fine_step) / np.log(ratio)
		extrapolated = values[-1] + fine_step / (ratio ** order - 1)
		assessment.update(
			observed_order = order,
			extrapolated_value = extrapolated,
			finest_error_estimate = abs(values[-1] - extrapolated) / abs(extrapolated))

	assessment["converged"] = bool(assessment["monotone"] and relative_changes[-1] < tolerance)
	return assessment


def run_h_refinement_study(level, road_chains, anchor_positions_m, valid_region, problem_settings, simp_settings,
							element_sizes_m, density_source, source_density, source_size_m, tolerance):
	element_sizes_m = np.sort(np.asarray(element_sizes_m, dtype=float))[::-1]	# coarse to fine
	if len(element_sizes_m) < 3:
		raise ValueError("Need at least three meshes for a convergence study")

	n_dofs, solve_times_s = [], []
	responses = {name: [] for name in RESPONSE_NAMES}

	print(f"  {'h [m]':>8} {'dofs':>9} {RESPONSE_LABELS['compliance_j']:>16} {RESPONSE_LABELS['joint_deflection_m']:>16}"
		f" {RESPONSE_LABELS['midspan_deflection_m']:>16} {'time [s]':>9}")
	for element_size_m in element_sizes_m:
		problem = build_plane_problem(level, road_chains, anchor_positions_m, valid_region, element_size_m, problem_settings)
		density = prolongate_density(source_density, source_size_m, element_size_m)

		start = time.perf_counter()
		evaluation = evaluate_design(problem, density, simp_settings, with_sensitivity=False)
		elapsed_s = time.perf_counter() - start

		probe_case_index = len(problem.load_cases.cases) // 2
		probe_case = problem.load_cases.cases[probe_case_index]
		probe_chain_mesh = problem.mesh.road_chain_meshes[probe_case.chain_index]
		probe_displacements = evaluation.displacements[:, probe_case_index]

		road_sag_m = -road_top_vertical_displacement(probe_chain_mesh, probe_displacements, probe_case.x_m, element_size_m)
		nearest_joint = np.argmin(np.abs(probe_chain_mesh.chain.joint_positions_m[:, 0] - probe_case.x_m))
		joint_sag_m = -probe_displacements[2 * probe_chain_mesh.joint_nodes[nearest_joint] + 1]

		n_dofs.append(problem.mesh.n_dofs)
		solve_times_s.append(elapsed_s)
		responses["compliance_j"].append(evaluation.compliance)
		responses["joint_deflection_m"].append(joint_sag_m)
		responses["midspan_deflection_m"].append(road_sag_m)
		print(f"  {element_size_m:8.5f} {n_dofs[-1]:9d} {evaluation.compliance:16.6f} {1000 * joint_sag_m:16.6f}"
			f" {1000 * road_sag_m:16.6f} {elapsed_s:9.2f}")

	responses = {name: np.array(values) for name, values in responses.items()}
	assessments = {name: assess_convergence(values, element_sizes_m, tolerance) for name, values in responses.items()}
	return ConvergenceResult(element_sizes_m, np.array(n_dofs), np.array(solve_times_s), responses, assessments, density_source)


def print_convergence_summary(result, tolerance):
	for name, assessment in result.assessments.items():
		print(f"\n  {name}")
		print(f"    relative change between successive meshes: {np.array2string(assessment['relative_changes'], precision=4)}")
		print(f"    monotone: {assessment['monotone']}   observed order: {assessment['observed_order']:.3f}")
		print(f"    Richardson extrapolation: {assessment['extrapolated_value']:.6g}"
			f"   finest-mesh error estimate: {100 * assessment['finest_error_estimate']:.3f} %")
		print(f"    converged (monotone and last change < {100 * tolerance:.1f} %): {assessment['converged']}")
