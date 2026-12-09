import sys
from pathlib import Path

import numpy as np

from ui import *
from parser import *
from pbclasses import *

from mesh import compute_valid_region, extract_road_chains
from problem import PlaneProblemSettings, build_plane_problem
from simp import SimpSettings, run_simp
from convergence import build_source_density, run_h_refinement_study, print_convergence_summary
from plots import save_density_image, save_density_snapshots, save_simp_history_plot, save_convergence_plot

###################################
# Parameters
###################################

LEVEL 	= "level1_road_only.layout.json"
RESULTS_DIR = Path(__file__).resolve().parent / "../results/level1/convergence_v5"

RUN_TOPOP = False
RUN_FEM_CONVERGENCE_STUDY = True


# Mesh 
PLANE_ELEM_SIZE_M 		= 0.125
# TRUSS_GRID_SIZE_M		= 0.25

VALID_REGION_MARGINS_M 	= (0, 0, 2, 1)	 	# Right/Left/Up/Down, how far to expand anchor node bounding box in meters
ROAD_THICKNESS_M		= 0.25				# Road quads are this deep below the road line (rounded to whole elements)

ANCHOR_FIXED_RADIUS_M	= 0.125			# Wood nodes within this square radius of an anchor are fixed
JOINT_TIE_RADIUS_M		= 0.125			# Road is welded to the wood grid within this distance (x) of each road joint



# Material 
MAX_STRAIN 			= 0.005 		# 0.01m deflection of a 2m beam = 0.005
MIN_LENGTH_M  		= 0.25		# Wasn't able to place them any closer in the editor
CROSS_SEC_AREA_M2 	= 1	
POISSON_RATIO		= 1/3		# Effective value for a pin joint truss modeled under 2D plane-stress is 1/3

WOOD_STRENGTH_N 	= 800	
WOOD_MAX_LEN_M 		= 2.02		
WOOD_E0 			= WOOD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)
WOOD_DENSITY_KG_PER_M2	= 1		# 2kg at max length over 2.02m, A = 1

ROAD_STRENGTH_N 	= 900		# From PB Wiki
ROAD_MAX_LEN_M 		= 2.00		# From PB Wiki
ROAD_E0				= ROAD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)
ROAD_DENSITY_KG_PER_M	= 2		# 4kg at max length over 2m

print(f"\nMaterial Properties:\n\tWood E = {WOOD_E0} N/m^2, Road E = {ROAD_E0} N/m^2\n") 



# Optimization
MAX_STEPS_1 		= 100
PENALTY_FACTOR_1 	= 3
PENALTY_CUTOFF_1 	= 0.2		# Which density does E switch from power penalty to linear
MIN_DENSITY_1 		= 0.01	
MIN_DCDP_1 			= -1e-9 
SMOOTHING_RADIUS_1 	= 0.2
OC_DAMPING_1		= 0.5
OC_MAX_CHANGE_1		= 0.2
MIN_DENSITY_CHANGE 	= 0.05		# Convergence criteria

TARGET_VOLUME_FRACTION_1 = 0.20

SNAPSHOT_EVERY_N_STEPS_1 = 10

# Simulation
GRAVITY = (0, -9.81)
DYNAMIC_AMPLIFICATION = 1.5
SNAPSHOTS_PER_ROAD	  = 10
VEHICLE_CONTACT_LENGTH_M = 0.5	# Vehicle weight is spread over this much road surface
VEHICLE_MASS_FALLBACK_KG = 50	# Used when the level file doesn't give the vehicle a mass

# Convergence study (h-refinement)
CONVERGENCE_ELEM_SIZES_M	= (0.125, 0.0625, 0.03125, 0.015625)
CONVERGENCE_DENSITY_SOURCE	= "uniform"	# "stage1", "uniform" or "random"
CONVERGENCE_UNIFORM_DENSITY	= 0.5
CONVERGENCE_RANDOM_SEED		= 0
CONVERGENCE_TOLERANCE		= 0.01		# Relative change between the two finest meshes



###################################
# Plane mesh setup
###################################

# Load the level
level_path = Path(__file__).resolve().parent / "../levels" / LEVEL
if not level_path.is_file():
	raise RuntimeError("Couldn't find level file!!!")
level = parse_level(level_path)

print(level.summary())


# Valid region is snapped to the coarsest mesh so every refinement covers the identical domain
anchor_positions_m = np.array([(anchor.pos.x, anchor.pos.y) for anchor in level.anchors])
road_chains = extract_road_chains(level)
road_joint_positions_m = np.vstack([road_chain.joint_positions_m for road_chain in road_chains])

region_snap_size_m = max(PLANE_ELEM_SIZE_M, *CONVERGENCE_ELEM_SIZES_M)
valid_region = compute_valid_region(anchor_positions_m, VALID_REGION_MARGINS_M, region_snap_size_m, road_joint_positions_m)

problem_settings = PlaneProblemSettings(
	road_thickness_m 			= ROAD_THICKNESS_M,
	anchor_fixed_radius_m 		= ANCHOR_FIXED_RADIUS_M,
	joint_tie_radius_m 			= JOINT_TIE_RADIUS_M,
	wood_youngs_modulus 		= WOOD_E0,
	road_youngs_modulus 		= ROAD_E0,
	wood_density_kg_per_m2 		= WOOD_DENSITY_KG_PER_M2,
	road_density_kg_per_m 		= ROAD_DENSITY_KG_PER_M,
	poisson_ratio 				= POISSON_RATIO,
	gravity_m_s2 				= GRAVITY,
	min_density 				= MIN_DENSITY_1,
	snapshots_per_road 			= SNAPSHOTS_PER_ROAD,
	dynamic_amplification 		= DYNAMIC_AMPLIFICATION,
	vehicle_contact_length_m 	= VEHICLE_CONTACT_LENGTH_M,
	vehicle_mass_fallback_kg 	= VEHICLE_MASS_FALLBACK_KG,
)

simp_settings = SimpSettings(
	max_steps 				= MAX_STEPS_1,
	penalty_factor 			= PENALTY_FACTOR_1,
	penalty_cutoff 			= PENALTY_CUTOFF_1,
	min_density 			= MIN_DENSITY_1,
	min_dcdp 				= MIN_DCDP_1,
	smoothing_radius_m 		= SMOOTHING_RADIUS_1,
	oc_damping 				= OC_DAMPING_1,
	oc_max_change 			= OC_MAX_CHANGE_1,
	min_density_change 		= MIN_DENSITY_CHANGE,
	target_volume_fraction 	= TARGET_VOLUME_FRACTION_1,
)

# Wood grid over the valid region, road quads tied to it at the joints, vehicle snapshot loads
plane_problem = build_plane_problem(level, road_chains, anchor_positions_m, valid_region, PLANE_ELEM_SIZE_M, problem_settings)
plane_mesh = plane_problem.mesh

print(f"\nPlane mesh (h = {PLANE_ELEM_SIZE_M} m):")
print(f"\tRegion x [{valid_region.x_min_m}, {valid_region.x_max_m}] m, y [{valid_region.y_min_m}, {valid_region.y_max_m}] m")
print(f"\t{plane_mesh.n_wood_elements} wood elements ({int(plane_mesh.design_cell_mask.sum())} designable), "
	f"{plane_mesh.n_road_elements} road elements, {plane_mesh.n_nodes} nodes, {plane_mesh.n_dofs} dofs")
print(f"\t{len(plane_problem.load_cases.cases)} load cases from {len(level.vehicles)} vehicle(s) x {SNAPSHOTS_PER_ROAD} snapshots\n")

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
stage1_result = None



if RUN_TOPOP:
	###################################
	# Stage 1 (plane)
	###################################

	print("Stage 1 (plane SIMP):")
	stage1_result = run_simp(plane_problem, simp_settings)

	print(f"\n\t{'Converged' if stage1_result.converged else 'Hit MAX_STEPS_1'} after {len(stage1_result.history.compliance)} steps, "
		f"final compliance {stage1_result.final_compliance:.4f} J\n")

	np.savez(RESULTS_DIR / "stage1_density.npz",
		density = stage1_result.density,
		element_size_m = PLANE_ELEM_SIZE_M,
		region_m = [valid_region.x_min_m, valid_region.x_max_m, valid_region.y_min_m, valid_region.y_max_m])


	###################################
	# Stage 2 (truss)
	###################################

	# Levelsets of density field
	# Only spawn truss joints inside the regions it found to be 1
	# Connect all nodes within max wood material distance iff the midpoint of the element would also be inside the valid region
	# Create truss mesh by adding onto existing roads. 
	# Same optimization structure but it should also have a check for whether any elements hit some percentage of the max stress allowed
	# before it can be considered converged.



	###################################
	# Post Processing
	###################################

	# Project edges to either 1 or 0
	# Exporting to PB, only nodes that have at least one nonzero edge 

	save_simp_history_plot(RESULTS_DIR / "stage1_history.png", stage1_result.history)
	save_density_image(RESULTS_DIR / "stage1_density.png", stage1_result.density, plane_mesh, "Stage 1 final density")
	save_density_snapshots(RESULTS_DIR / "stage1_snapshots", stage1_result.history, plane_mesh, SNAPSHOT_EVERY_N_STEPS_1)


if RUN_FEM_CONVERGENCE_STUDY:
	# --------------
	# FEM Convergence study
	# -------------- 
	print("FEM h-refinement study:")

	source_density, source_size_m = build_source_density(
		CONVERGENCE_DENSITY_SOURCE, valid_region, max(CONVERGENCE_ELEM_SIZES_M), simp_settings,
		CONVERGENCE_UNIFORM_DENSITY, CONVERGENCE_RANDOM_SEED,
		stage1_density = stage1_result.density if stage1_result is not None else None,
		stage1_size_m = PLANE_ELEM_SIZE_M)

	convergence_result = run_h_refinement_study(
		level, road_chains, anchor_positions_m, valid_region, problem_settings, simp_settings,
		CONVERGENCE_ELEM_SIZES_M, CONVERGENCE_DENSITY_SOURCE, source_density, source_size_m, CONVERGENCE_TOLERANCE)

	print_convergence_summary(convergence_result, CONVERGENCE_TOLERANCE)
	save_convergence_plot(RESULTS_DIR / "fem_convergence.png", convergence_result)
