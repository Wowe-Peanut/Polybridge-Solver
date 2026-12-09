from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from convergence import RESPONSE_LABELS


def draw_density(axis, density, mesh, title=None):
	region = mesh.valid_region
	axis.imshow(density, origin="lower", cmap="gray_r", vmin=0, vmax=1, interpolation="nearest",
				extent=(region.x_min_m, region.x_max_m, region.y_min_m, region.y_max_m))
	for chain_mesh in mesh.road_chain_meshes:
		joints_m = chain_mesh.chain.joint_positions_m
		axis.plot(joints_m[:, 0], joints_m[:, 1], color="tab:red", linewidth=1.5)
		axis.plot(joints_m[:, 0], joints_m[:, 1], "o", color="tab:red", markersize=3)
	axis.plot(mesh.anchor_positions_m[:, 0], mesh.anchor_positions_m[:, 1], "s", color="tab:blue", markersize=6)
	axis.set_aspect("equal")
	axis.set_xlabel("x [m]")
	axis.set_ylabel("y [m]")
	if title:
		axis.set_title(title)


def save_density_image(path, density, mesh, title=None):
	figure, axis = plt.subplots(figsize=(10, 10 * density.shape[0] / density.shape[1] + 0.8))
	draw_density(axis, density, mesh, title)
	figure.tight_layout()
	figure.savefig(path, dpi=150)
	plt.close(figure)


def save_density_snapshots(directory, history, mesh, every_n_steps):
	directory = Path(directory)
	directory.mkdir(parents=True, exist_ok=True)
	last_step = len(history.density_snapshots) - 1
	for step, density in enumerate(history.density_snapshots):
		if step % every_n_steps == 0 or step == last_step:
			save_density_image(directory / f"stage1_step_{step:03d}.png", density, mesh, f"Stage 1, step {step}")


def save_simp_history_plot(path, history):
	steps = np.arange(1, len(history.compliance) + 1)
	figure, axes = plt.subplots(1, 3, figsize=(14, 4))

	axes[0].plot(steps, history.compliance)
	axes[0].set_ylabel("compliance [J]")
	axes[1].plot(steps, history.volume_fraction, label="volume fraction")
	axes[1].plot(steps, history.grey_fraction, label="grey fraction")
	axes[1].legend()
	axes[2].semilogy(steps, history.max_density_change)
	axes[2].set_ylabel("max density change")

	for axis in axes:
		axis.set_xlabel("step")
		axis.grid(alpha=0.3)
	figure.tight_layout()
	figure.savefig(path, dpi=150)
	plt.close(figure)


def save_convergence_plot(path, result):
	names = list(result.responses)
	figure, axes = plt.subplots(2, len(names), figsize=(5 * len(names), 8), squeeze=False)
	sizes_m = result.element_sizes_m

	for column, name in enumerate(names):
		values = result.responses[name]
		assessment = result.assessments[name]
		scale = 1000 if name.endswith("_m") else 1
		label = RESPONSE_LABELS[name]

		axis = axes[0, column]
		axis.semilogx(sizes_m, scale * values, "o-")
		if not np.isnan(assessment["extrapolated_value"]):
			axis.axhline(scale * assessment["extrapolated_value"], linestyle="--", color="tab:red", label="Richardson limit")
			axis.legend()
		axis.set_xlabel("element size h [m]")
		axis.set_ylabel(label)
		axis.set_xticks(sizes_m, [f"{size:g}" for size in sizes_m])
		axis.minorticks_off()
		axis.invert_xaxis()
		axis.grid(alpha=0.3, which="both")

		axis = axes[1, column]
		if not np.isnan(assessment["extrapolated_value"]):
			errors = np.abs(values - assessment["extrapolated_value"]) / abs(assessment["extrapolated_value"])
			axis.loglog(sizes_m, errors, "o-", label="relative error vs. extrapolated")
			reference = errors[-1] * (sizes_m / sizes_m[-1]) ** assessment["observed_order"]
			axis.loglog(sizes_m, reference, "k--", label=f"slope {assessment['observed_order']:.2f}")
			axis.legend()
		axis.set_xlabel("element size h [m]")
		axis.set_ylabel("relative error")
		axis.set_xticks(sizes_m, [f"{size:g}" for size in sizes_m])
		axis.minorticks_off()
		axis.invert_xaxis()
		axis.grid(alpha=0.3, which="both")

	figure.suptitle(f"h-refinement study ({result.density_source} density field)")
	figure.tight_layout()
	figure.savefig(path, dpi=150)
	plt.close(figure)
