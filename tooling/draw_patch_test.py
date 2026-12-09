import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUTPUT_PATH = "patch_test_grid.png"

CELLS_X, CELLS_Y = 6, 4
ELEMENT_SIZE_M = 0.25
STRAIN_XX, STRAIN_YY = 1e-3, -4e-4
DISPLACEMENT_EXAGGERATION = 120

length_m, height_m = CELLS_X * ELEMENT_SIZE_M, CELLS_Y * ELEMENT_SIZE_M
x_nodes = np.arange(CELLS_X + 1) * ELEMENT_SIZE_M
y_nodes = np.arange(CELLS_Y + 1) * ELEMENT_SIZE_M
grid_x, grid_y = np.meshgrid(x_nodes, y_nodes)

displacement_x = STRAIN_XX * (grid_x - length_m * grid_y / height_m)
displacement_y = STRAIN_YY * (grid_y - height_m * grid_x / length_m)
deformed_x = grid_x + DISPLACEMENT_EXAGGERATION * displacement_x
deformed_y = grid_y + DISPLACEMENT_EXAGGERATION * displacement_y

held_points_m = [(0.0, 0.0), (length_m, height_m)]

figure, axis = plt.subplots(figsize=(9, 6))

for row in range(CELLS_Y + 1):
	axis.plot(grid_x[row], grid_y[row], color="black", linewidth=1)
	axis.plot(deformed_x[row], deformed_y[row], color="tab:blue", linewidth=1.5, linestyle=":")
for column in range(CELLS_X + 1):
	axis.plot(grid_x[:, column], grid_y[:, column], color="black", linewidth=1)
	axis.plot(deformed_x[:, column], deformed_y[:, column], color="tab:blue", linewidth=1.5, linestyle=":")

held_x, held_y = zip(*held_points_m)
axis.plot(held_x, held_y, "o", color="red", markersize=9, zorder=5)

axis.set_aspect("equal")
axis.set_xlabel("x [m]")
axis.set_ylabel("y [m]")
axis.spines[["top", "right"]].set_visible(False)

axis.legend(
	handles = [
		Line2D([], [], color="black", linewidth=1, label="Original grid"),
		Line2D([], [], color="tab:blue", linewidth=1.5, linestyle=":", label=f"Deformed grid (exaggerated)"),
		Line2D([], [], color="red", marker="o", markersize=9, linestyle="", label="Held points"),
	],
	loc = "upper center",
	bbox_to_anchor = (0.5, -0.14),
	ncol = 3,
	frameon = False)

figure.tight_layout()
figure.savefig(OUTPUT_PATH, dpi=170, bbox_inches="tight")