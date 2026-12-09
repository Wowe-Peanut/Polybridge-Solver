
import sys
from pathlib import Path

from ui import *
from parser import *
from pbclasses import *

###################################
# Parameters
###################################

LEVEL = "level1_road_only.layout.json"




# Mesh 
PLANE_ELEM_PER_METER = 4		# Resolution of stage 1 mesh
TRUSS_NODE_PER_METER = 4		# Resolution of stage 2 mesh
VALID_REGION_MARGINS = (0, 0, 2, 2)	 # Right/Left/Up/Down, how far to expand anchor node bounding box in meters



# Material 
MAX_STRAIN 			= 0.005 	# 0.01m deflection of a 2m beam = 0.005
MIN_LENGTH_M  		= 0.25		# Wasn't able to place them any closer in the editor
CROSS_SEC_AREA_M2 	= 1
POISSON_RATIO		= 1/3		# Effective value for a pin joint truss modeled under 2D plane-stress is 1/3

WOOD_STRENGTH_N 	= 800
WOOD_MAX_LEN_M 		= 2.02
WOOD_E0 			= WOOD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)

ROAD_STRENGTH_N 	= 900
ROAD_MAX_LEN_M 		= 2.00
ROAD_E0				= ROAD_STRENGTH_N / (CROSS_SEC_AREA_M2 * MAX_STRAIN)

print(f"\nMaterial Properties:\n\tWood E = {WOOD_E0} N/m^2, Road E = {ROAD_E0} N/m^2\n") 



# Optimization








###################################
# Optimization 1 (plane)
###################################


# --------------
# Mesh Setup 
# -------------- 

# Load the level
level_path = Path(__file__).resolve().parent / "../levels" / LEVEL
if not level_path.is_file():
	raise RuntimeError("Couldn't find level file!!!")
level = parse_level(level_path)

print(level.summary())


# Find the valid region around the anchor points



# 





# --------------
# SIMP Loop
# -------------- 





###################################
# Optimization 2 (truss)
###################################

# --------------
# Mesh Setup 
# -------------- 


# --------------
# SIMP or SA loop idk yet
# -------------- 





###################################
# Post Processing
###################################

# --------------
# Exporting to PB
# --------------

# --------------
# Compliance conversion plots
# -------------- 

# --------------
# FEM Convergence study
# -------------- 


