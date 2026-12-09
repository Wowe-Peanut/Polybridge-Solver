
import sys
from pathlib import Path

from ui import *
from parser import *
from pbclasses import *

###################################
# Parameters
###################################

LEVEL 	= "level1_road_only.layout.json"
OUTPUT	= "level1_solved.layout"

RUN_TOPOP = True
RUN_FEM_CONVERGENCE_STUDY = False


# Mesh 
PLANE_ELEM_SIZE_M 		= 0.25
TRUSS_GRID_SIZE_M		= 0.25
VALID_REGION_MARGINS_M 	= (0, 0, 2, 2)	 # Right/Left/Up/Down, how far to expand anchor node bounding box in meters



# Material 
MAX_STRAIN 			= 0.005 	# 0.01m deflection of a 2m beam = 0.005
MIN_LENGTH_M  		= 0.25		# Wasn't able to place them any closer in the editor
CROSS_SEC_AREA_M2 	= 1	
POISSON_RATIO		= 1/3		# Effective value for a pin joint truss modeled under 2D plane-stress is 1/3

WOOD_STRENGTH_N 	= 800		# From PB Wiki
WOOD_MAX_LEN_M 		= 2.02		# From PB Wiki
WOOD_E0 			= WOOD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)

ROAD_STRENGTH_N 	= 900		# From PB Wiki
ROAD_MAX_LEN_M 		= 2.00		# From PB Wiki
ROAD_E0				= ROAD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)



print(f"\nMaterial Properties:\n\tWood E = {WOOD_E0} N/m^2, Road E = {ROAD_E0} N/m^2\n") 



# Optimization
MAX_STEPS_1 		= 100
PENALTY_FACTOR_1 	= 3
PENALTY_CUTOFF_1 	= 0.2		# Which density does E switch from power penalty to linear
MIN_DENSITY_1 		= 0.01	
MIN_DCDP_1 			= -1e-9 
SMOOTHING_RADIUS_1 	= 0.5
OC_DAMPING_1		= 0.5
OC_MAX_CHANGE_1		= 0.2
MIN_DENSITY_CHANGE 	= 0.005		# Convergence criteria

# Simulation
GRAVITY = (0, -9.81)
DYNAMIC_AMPLIFICATION = 3
SNAPSHOTS_PER_ROAD	  = 5



###################################
# Plane mesh setup
###################################

# Load the level
level_path = Path(__file__).resolve().parent / "../levels" / LEVEL
if not level_path.is_file():
	raise RuntimeError("Couldn't find level file!!!")
level = parse_level(level_path)

print(level.summary())


# Find the valid region around the anchor points

# Create wood elements subdividing the entire bounding box (THESE ELEMENTS ARE NOT CONSTANT)

# Create road elements over top the wood elements connected only at road nodes (THESE ELEMENTS ARE CONSTANT)

# Calculate default quad element stiffness matrix

# Calculate applied forces of each vehicle at each snapshot
	# Each road will have some snapshots that represent a point along the road
	# At each point the whole weight of the car will be applied there 
	
	# Take the normal force of the road at that element, scale by the amplifcation factor.
	# Now because the road elements are quads, just apply evenly to the nodes of the closest road quads for nodes
	# and in the 2nd stage, use the linear shape functions to apply a ratio of the calculated applied force to the 
	# roads two elements 



if RUN_TOPOP:
	pass
	###################################
	# Stage 1 (plane)
	###################################

	# Initialize density field, current target volume

	# Start SIMP iteration loop

		# For each snapshot along road 
			# solve FEM
			
			# calculate sensitivities (including gravity self weight, equally distributed to nodes)

		# ensemble snapshot sensitivities into one sensitivity per element

		# sensitivity filtering (derivatives of this step not considered, cone filtering)
"""
$$s_i'=\frac{\sum_j w_{ij}s_j \nu_j}{\sum_j w_{ij} \nu_j},$$
where
$$w_{ij}=\max\{0, r-\text{dist}(i,j)\},$$
"""

		# Optimality criteria (find lambda such that we hit the target volume and scale)
		
		# Check for convergence with density change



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
	
	# Compliance conversion plots
	
	# Save snapshots of stage 1 to images


if RUN_FEM_CONVERGENCE_STUDY:
	# --------------
	# FEM Convergence study
	# -------------- 
	pass

