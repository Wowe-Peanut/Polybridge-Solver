from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

from parser import parse_level

from mesh import ValidRegion, build_plane_mesh, extract_road_chains
from plots import draw_density

###################################
# Parameters
###################################

LEVEL 			= "level1_road_only.layout.json"
DENSITY_FILE 	= "level1/v3/stage1_density.npz"		# Written by main.py when RUN_TOPOP is True
OUTPUT 			= "stage1_density_and_road_mesh.png"
RESULTS_DIR 	= Path(__file__).resolve().parent / "../results"

# Mesh settings that main.py doesn't save with the density (keep in step with main.py)
ROAD_THICKNESS_M 		= 0.15
ANCHOR_FIXED_RADIUS_M 	= 0.05
JOINT_TIE_RADIUS_M 		= 0.05

# Drawing
FIGURE_WIDTH_IN 		= 16
GRIDLINE_COLOR 			= "tab:gray"
GRIDLINE_WIDTH 			= 0.4
GRIDLINE_ALPHA 			= 0.4
ROAD_ELEMENT_COLOR 		= "#dbeafe"
TIED_ELEMENT_COLOR 		= "#fdba74"
ROAD_EDGE_COLOR 		= "#1f2937"
TIED_NODE_COLOR 		= "#c2410c"



###################################
# Load level, density and mesh
###################################

level = parse_level(Path(__file__).resolve().parent / "../levels" / LEVEL)

density_path = RESULTS_DIR / DENSITY_FILE
if not density_path.is_file():
	raise RuntimeError(f"Couldn't find {density_path}, run main.py with RUN_TOPOP = True first")
saved = np.load(density_path)
density = saved["density"]
element_size_m = float(saved["element_size_m"])
valid_region = ValidRegion(*[float(value) for value in saved["region_m"]])

anchor_positions_m = np.array([(anchor.pos.x, anchor.pos.y) for anchor in level.anchors])
road_chains = extract_road_chains(level)
mesh = build_plane_mesh(road_chains, anchor_positions_m, valid_region, element_size_m,
						ROAD_THICKNESS_M, ANCHOR_FIXED_RADIUS_M, JOINT_TIE_RADIUS_M)

if density.shape != (mesh.cells_y, mesh.cells_x):
	raise RuntimeError("Saved density doesn't match the mesh built from this level, check the level and mesh settings")



###################################
# Road elements and their connections to the wood grid
###################################

node_is_wood_node = np.arange(mesh.n_nodes) < mesh.n_wood_nodes
element_touches_wood = node_is_wood_node[mesh.road_element_nodes].any(axis=1)
tied_node_ids = np.unique(mesh.road_element_nodes[node_is_wood_node[mesh.road_element_nodes]])

print(f"{mesh.n_road_elements} road elements, {int(element_touches_wood.sum())} connected to the wood grid "
	f"through {len(tied_node_ids)} shared nodes")



###################################
# Draw
###################################

x_extent_m = valid_region.x_max_m - valid_region.x_min_m
y_extent_m = valid_region.y_max_m - valid_region.y_min_m
figure, (density_axis, road_axis) = plt.subplots(1, 2, figsize=(FIGURE_WIDTH_IN, FIGURE_WIDTH_IN / 2 * y_extent_m / x_extent_m + 1.0))

# Left: final density with the element grid and the road line
draw_density(density_axis, density, mesh, "Density Field")
x_lines_m = valid_region.x_min_m + np.arange(mesh.cells_x + 1) * element_size_m
y_lines_m = valid_region.y_min_m + np.arange(mesh.cells_y + 1) * element_size_m
density_axis.vlines(x_lines_m, valid_region.y_min_m, valid_region.y_max_m,
					color=GRIDLINE_COLOR, linewidth=GRIDLINE_WIDTH, alpha=GRIDLINE_ALPHA, zorder=1)
density_axis.hlines(y_lines_m, valid_region.x_min_m, valid_region.x_max_m,
					color=GRIDLINE_COLOR, linewidth=GRIDLINE_WIDTH, alpha=GRIDLINE_ALPHA, zorder=1)

# Right: road elements only, each its own box
for element_nodes, touches_wood in zip(mesh.road_element_nodes, element_touches_wood):
	road_axis.add_patch(Polygon(
		mesh.node_coordinates_m[element_nodes], closed=True,
		facecolor = TIED_ELEMENT_COLOR if touches_wood else ROAD_ELEMENT_COLOR,
		edgecolor = ROAD_EDGE_COLOR, linewidth=0.8))

road_axis.legend(handles=[
	Patch(facecolor=ROAD_ELEMENT_COLOR, edgecolor=ROAD_EDGE_COLOR, label="road element"),
	Patch(facecolor=TIED_ELEMENT_COLOR, edgecolor=ROAD_EDGE_COLOR, label="road element connected to wood grid")
], loc="upper right", frameon=False)
road_axis.set_title("Road elements")
road_axis.set_xlabel("x [m]")
road_axis.set_ylabel("y [m]")

for axis in (density_axis, road_axis):
	axis.set_xlim(valid_region.x_min_m, valid_region.x_max_m)
	axis.set_ylim(valid_region.y_min_m, valid_region.y_max_m)
	axis.set_aspect("equal")

figure.tight_layout()
figure.savefig(RESULTS_DIR / OUTPUT, dpi=170)
print(f"Saved {RESULTS_DIR / OUTPUT}")