import sys
from pathlib import Path

import numpy as np

from parser import parse_level

from fem import PlaneFemModel, quad_element_stiffness
from mesh import PlaneMesh, ValidRegion, compute_valid_region, extract_road_chains
from problem import PlaneProblemSettings, build_plane_problem
from simp import SimpSettings, evaluate_design, stiffness_factor

###################################
# Parameters
###################################

LEVEL 	= "level1_road_only.layout.json"

# Problem used for the equilibrium and energy checks (keep in step with main.py)
ELEM_SIZE_M 			= 0.25
VALID_REGION_MARGINS_M 	= (0, 0, 2, 2)
ROAD_THICKNESS_M		= 0.25
ANCHOR_FIXED_RADIUS_M	= 0.5
JOINT_TIE_RADIUS_M		= 0.25
POISSON_RATIO			= 1/3
WOOD_E0 				= 160000.0
ROAD_E0					= 180000.0
WOOD_DENSITY_KG_PER_M2	= 1
ROAD_DENSITY_KG_PER_M	= 2
GRAVITY 				= (0, -9.81)
DYNAMIC_AMPLIFICATION 	= 3
SNAPSHOTS_PER_ROAD		= 5
VEHICLE_CONTACT_LENGTH_M = 0.5
VEHICLE_MASS_FALLBACK_KG = 20
MIN_DENSITY_1 			= 0.01
PENALTY_FACTOR_1 		= 3
PENALTY_CUTOFF_1 		= 0.2

# Patch test
PATCH_TEST_CELLS 			= (6, 4)
PATCH_TEST_ELEMENT_SIZE_M 	= 0.25
PATCH_TEST_YOUNGS_MODULUS 	= 1000.0
PATCH_TEST_STRAIN_XX 		= 1e-3
PATCH_TEST_STRAIN_YY 		= -4e-4

# Tolerances
STIFFNESS_TOLERANCE 	= 1e-10
PATCH_TEST_TOLERANCE 	= 1e-10
EQUILIBRIUM_TOLERANCE 	= 1e-8
ENERGY_TOLERANCE 		= 1e-10



###################################
# Helpers
###################################

def build_bridge_problem():
	level_path = Path(__file__).resolve().parent / "../levels" / LEVEL
	if not level_path.is_file():
		raise RuntimeError("Couldn't find level file!!!")
	level = parse_level(level_path)

	anchor_positions_m = np.array([(anchor.pos.x, anchor.pos.y) for anchor in level.anchors])
	road_chains = extract_road_chains(level)
	road_joint_positions_m = np.vstack([road_chain.joint_positions_m for road_chain in road_chains])
	valid_region = compute_valid_region(anchor_positions_m, VALID_REGION_MARGINS_M, ELEM_SIZE_M, road_joint_positions_m)

	problem_settings = PlaneProblemSettings(
		road_thickness_m = ROAD_THICKNESS_M,
		anchor_fixed_radius_m = ANCHOR_FIXED_RADIUS_M,
		joint_tie_radius_m = JOINT_TIE_RADIUS_M,
		wood_youngs_modulus = WOOD_E0,
		road_youngs_modulus = ROAD_E0,
		wood_density_kg_per_m2 = WOOD_DENSITY_KG_PER_M2,
		road_density_kg_per_m = ROAD_DENSITY_KG_PER_M,
		poisson_ratio = POISSON_RATIO,
		gravity_m_s2 = GRAVITY,
		min_density = MIN_DENSITY_1,
		snapshots_per_road = SNAPSHOTS_PER_ROAD,
		dynamic_amplification = DYNAMIC_AMPLIFICATION,
		vehicle_contact_length_m = VEHICLE_CONTACT_LENGTH_M,
		vehicle_mass_fallback_kg = VEHICLE_MASS_FALLBACK_KG,
	)
	simp_settings = SimpSettings(
		max_steps = 1,
		penalty_factor = PENALTY_FACTOR_1,
		penalty_cutoff = PENALTY_CUTOFF_1,
		min_density = MIN_DENSITY_1,
		min_dcdp = -1e-9,
		smoothing_radius_m = 0.5,
		oc_damping = 0.5,
		oc_max_change = 0.2,
		min_density_change = 0.005,
		target_volume_fraction = 0.25,
	)
	problem = build_plane_problem(level, road_chains, anchor_positions_m, valid_region, ELEM_SIZE_M, problem_settings)
	return problem, simp_settings


def random_density(problem, seed):
	rng = np.random.default_rng(seed)
	mesh = problem.mesh
	density = rng.uniform(0.05, 1.0, (mesh.cells_y, mesh.cells_x))
	density[~mesh.design_cell_mask] = 1.0
	return density



def build_rectangle_model(cells_x, cells_y, element_size_m, fixed_nodes):
	node_ix, node_iy = np.meshgrid(np.arange(cells_x + 1), np.arange(cells_y + 1))
	node_coordinates = np.column_stack([node_ix.ravel(), node_iy.ravel()]) * element_size_m
	cell_i, cell_j = np.meshgrid(np.arange(cells_x), np.arange(cells_y))
	lower_left = (cell_j * (cells_x + 1) + cell_i).ravel()

	fixed_node_mask = np.zeros(len(node_coordinates), dtype=bool)
	fixed_node_mask[fixed_nodes] = True

	mesh = PlaneMesh(
		element_size_m = element_size_m,
		cells_x = cells_x,
		cells_y = cells_y,
		valid_region = ValidRegion(0.0, cells_x * element_size_m, 0.0, cells_y * element_size_m),
		node_coordinates_m = node_coordinates,
		n_wood_nodes = len(node_coordinates),
		wood_element_nodes = np.column_stack([lower_left, lower_left + 1, lower_left + cells_x + 2, lower_left + cells_x + 1]),
		road_element_nodes = np.zeros((0, 4), dtype=int),
		road_chain_meshes = [],
		fixed_node_mask = fixed_node_mask,
		design_cell_mask = np.ones((cells_y, cells_x), dtype=bool),
		anchor_positions_m = np.zeros((0, 2)),
		road_node_id_by_key = {},
	)
	model = PlaneFemModel(
		mesh,
		road_youngs_modulus = 1.0,
		wood_density_kg_per_m2 = 0.0,
		road_density_kg_per_m = 0.0,
		road_thickness_m = element_size_m,
		poisson_ratio = POISSON_RATIO,
		gravity_m_s2 = (0, 0),
		min_density = MIN_DENSITY_1)
	return mesh, model


def boundary_traction_nodal_forces(mesh, stress_tensor):
	"""Consistent nodal forces of the traction (stress . normal) on all four sides of the rectangle."""
	cells_x, cells_y = mesh.cells_x, mesh.cells_y
	node_id = lambda i, j: j * (cells_x + 1) + i
	sides = [
		([node_id(i, 0) for i in range(cells_x + 1)], (0, -1)),
		([node_id(i, cells_y) for i in range(cells_x + 1)], (0, 1)),
		([node_id(0, j) for j in range(cells_y + 1)], (-1, 0)),
		([node_id(cells_x, j) for j in range(cells_y + 1)], (1, 0)),
	]

	forces = np.zeros(mesh.n_dofs)
	for side_nodes, normal in sides:
		traction = stress_tensor @ np.array(normal)
		tributary_lengths = np.full(len(side_nodes), mesh.element_size_m)
		tributary_lengths[[0, -1]] /= 2
		for node, tributary_length in zip(side_nodes, tributary_lengths):
			forces[2 * node:2 * node + 2] += tributary_length * traction
	return forces



###################################
# Checks
###################################

def check_element_stiffness():
	messages = []
	passed = True
	for width, height in ((0.25, 0.25), (0.5, 0.125), (2.0, 0.3)):
		stiffness = quad_element_stiffness(width, height, POISSON_RATIO)
		eigenvalues = np.linalg.eigvalsh(stiffness)

		asymmetry = np.abs(stiffness - stiffness.T).max() / np.abs(stiffness).max()
		rigid_body_modes = int(np.sum(np.abs(eigenvalues) < STIFFNESS_TOLERANCE * eigenvalues.max()))
		smallest_elastic_ratio = eigenvalues[3] / eigenvalues.max()

		passed &= asymmetry < STIFFNESS_TOLERANCE and rigid_body_modes == 3 and smallest_elastic_ratio > 0
		messages.append(f"{width}x{height}: asymmetry {asymmetry:.1e}, {rigid_body_modes} rigid-body modes, "
						f"smallest elastic eigenvalue / largest {smallest_elastic_ratio:.2f}")
	return passed, "; ".join(messages)


def check_patch_test():
	cells_x, cells_y = PATCH_TEST_CELLS
	element_size_m = PATCH_TEST_ELEMENT_SIZE_M
	length_m, height_m = cells_x * element_size_m, cells_y * element_size_m
	strain_xx, strain_yy = PATCH_TEST_STRAIN_XX, PATCH_TEST_STRAIN_YY

	# Constant strain field that is zero at the lower left and upper right corners, so only those two nodes need fixing
	engineering_shear = -(strain_xx * length_m / height_m + strain_yy * height_m / length_m)
	corner_nodes = [0, (cells_y + 1) * (cells_x + 1) - 1]
	mesh, model = build_rectangle_model(cells_x, cells_y, element_size_m, corner_nodes)

	x_m, y_m = mesh.node_coordinates_m[:, 0], mesh.node_coordinates_m[:, 1]
	exact = np.zeros(mesh.n_dofs)
	exact[0::2] = strain_xx * (x_m - length_m * y_m / height_m)
	exact[1::2] = strain_yy * (y_m - height_m * x_m / length_m)

	constitutive = PATCH_TEST_YOUNGS_MODULUS / (1 - POISSON_RATIO ** 2) * np.array(
		[[1, POISSON_RATIO, 0], [POISSON_RATIO, 1, 0], [0, 0, (1 - POISSON_RATIO) / 2]])
	stress_xx, stress_yy, stress_xy = constitutive @ np.array([strain_xx, strain_yy, engineering_shear])
	forces = boundary_traction_nodal_forces(mesh, np.array([[stress_xx, stress_xy], [stress_xy, stress_yy]]))

	wood_moduli = np.full(mesh.n_wood_elements, PATCH_TEST_YOUNGS_MODULUS)
	displacements, _ = model.solve(wood_moduli, np.ones(mesh.n_wood_elements), forces[:, None])

	relative_error = np.abs(displacements[:, 0] - exact).max() / np.abs(exact).max()
	return relative_error < PATCH_TEST_TOLERANCE, (f"PlaneFemModel.solve, {cells_x}x{cells_y} grid, constant strain with all three components "
													f"driven by exact boundary tractions, max relative error {relative_error:.1e}")


def check_equilibrium_and_energy(problem, simp_settings):
	mesh, model = problem.mesh, problem.model
	density = random_density(problem, seed=1)
	density_flat = density.ravel()

	displacements = evaluate_design(problem, density, simp_settings, with_sensitivity=False).displacements
	wood_moduli = WOOD_E0 * stiffness_factor(density_flat, simp_settings.penalty_factor, simp_settings.penalty_cutoff)
	stiffness = model.assemble_stiffness(wood_moduli)
	applied_forces = problem.load_cases.forces + (model.road_self_weight + model.wood_self_weight(density_flat))[:, None]
	residual = stiffness @ displacements - applied_forces

	free_residual = np.abs(residual[model.free_dofs]).max() / np.abs(applied_forces).max()

	reactions = np.zeros_like(residual)
	reactions[model.fixed_dofs] = residual[model.fixed_dofs]
	net_forces = applied_forces + reactions
	force_balance = np.abs(net_forces[0::2].sum(axis=0)).max() + np.abs(net_forces[1::2].sum(axis=0)).max()
	force_balance /= np.abs(applied_forces[1::2].sum(axis=0)).max()

	x_m, y_m = mesh.node_coordinates_m[:, 0, None], mesh.node_coordinates_m[:, 1, None]
	moment_about_origin = np.abs((x_m * net_forces[1::2] - y_m * net_forces[0::2]).sum(axis=0)).max()
	moment_balance = moment_about_origin / np.abs(x_m * applied_forces[1::2] - y_m * applied_forces[0::2]).sum(axis=0).max()

	energy_from_stiffness = np.einsum("ik,ik->k", displacements, stiffness @ displacements)
	energy_from_loads = np.einsum("ik,ik->k", applied_forces, displacements)
	energy_mismatch = np.abs(energy_from_stiffness - energy_from_loads).max() / energy_from_loads.max()

	passed = (free_residual < EQUILIBRIUM_TOLERANCE and force_balance < EQUILIBRIUM_TOLERANCE
			and moment_balance < EQUILIBRIUM_TOLERANCE and energy_mismatch < ENERGY_TOLERANCE)
	return passed, (f"random density, {displacements.shape[1]} load cases: free-dof residual {free_residual:.1e}, "
					f"force balance {force_balance:.1e}, moment balance {moment_balance:.1e}, u'Ku vs F.u mismatch {energy_mismatch:.1e}")



###################################
# Run
###################################

problem, simp_settings = build_bridge_problem()

checks = [
	("element stiffness", check_element_stiffness, ()),
	("patch test", check_patch_test, ()),
	("equilibrium and energy", check_equilibrium_and_energy, (problem, simp_settings)),
]

print("\nVerification checks\n")
all_passed = True
for name, check, arguments in checks:
	passed, message = check(*arguments)
	all_passed &= bool(passed)
	print(f"[{'PASS' if passed else 'FAIL'}] {name}\n\t{message}\n")

print("All checks passed" if all_passed else "Some checks FAILED")
sys.exit(0 if all_passed else 1)