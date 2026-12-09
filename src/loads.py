from dataclasses import dataclass

import numpy as np


@dataclass
class LoadCase:
	vehicle_index: int
	chain_index: int
	x_m: float
	mass_kg: float


@dataclass
class VehicleLoadCases:
	cases: list
	forces: np.ndarray		# (n_dofs, n_cases)


def road_top_node_weights(chain_mesh, center_x_m, contact_length_m, element_size_m):
	"""Consistent nodal weights (summing to 1) of a uniform traction over [center - L/2, center + L/2] on the road surface."""
	chain = chain_mesh.chain
	interval_start_m = max(center_x_m - contact_length_m / 2, chain.x_start_m)
	interval_end_m = min(center_x_m + contact_length_m / 2, chain.x_end_m)

	column_start_m = chain_mesh.column_left_x_m
	overlap_start_m = np.maximum(interval_start_m, column_start_m)
	overlap_end_m = np.minimum(interval_end_m, column_start_m + element_size_m)
	overlapping = overlap_end_m > overlap_start_m

	xi_start = (overlap_start_m - column_start_m) / element_size_m
	xi_end = (overlap_end_m - column_start_m) / element_size_m
	right_share = element_size_m * (xi_end ** 2 - xi_start ** 2) / 2
	left_share = element_size_m * (xi_end - xi_start) - right_share

	nodes = np.concatenate([chain_mesh.top_left_nodes[overlapping], chain_mesh.top_right_nodes[overlapping]])
	weights = np.concatenate([left_share[overlapping], right_share[overlapping]])
	return nodes, weights / weights.sum()


def road_top_vertical_displacement(chain_mesh, displacements, x_m, element_size_m):
	"""Linear interpolation of uy along the road surface at x_m."""
	column = np.clip(np.searchsorted(chain_mesh.column_left_x_m, x_m, side="right") - 1, 0, len(chain_mesh.column_left_x_m) - 1)
	xi = (x_m - chain_mesh.column_left_x_m[column]) / element_size_m
	left_uy = displacements[2 * chain_mesh.top_left_nodes[column] + 1]
	right_uy = displacements[2 * chain_mesh.top_right_nodes[column] + 1]
	return (1 - xi) * left_uy + xi * right_uy


def build_vehicle_load_cases(level, mesh, snapshots_per_road, dynamic_amplification, contact_length_m,
							gravity_m_s2, fallback_mass_kg):
	if not level.vehicles:
		raise ValueError("Level has no vehicles, so there is nothing to load the bridge with")

	gravity_m_s2 = np.asarray(gravity_m_s2, dtype=float)
	cases = []
	nodal_force_columns = []

	for vehicle_index, vehicle in enumerate(level.vehicles):
		vehicle_position_m = (vehicle.pos.x, vehicle.pos.y)
		chain_index = int(np.argmin([chain_mesh.chain.distance_to_joints_m(vehicle_position_m)
									for chain_mesh in mesh.road_chain_meshes]))
		chain_mesh = mesh.road_chain_meshes[chain_index]
		chain = chain_mesh.chain
		mass_kg = vehicle.mass if vehicle.mass else fallback_mass_kg

		for snapshot in range(snapshots_per_road):
			x_m = chain.x_start_m + (snapshot + 1) / (snapshots_per_road + 1) * (chain.x_end_m - chain.x_start_m)

			slope_angle = chain.slope_angle_at(x_m)
			road_normal = np.array([-np.sin(slope_angle), np.cos(slope_angle)])
			weight_vector = mass_kg * gravity_m_s2
			load_vector = dynamic_amplification * np.dot(weight_vector, road_normal) * road_normal

			nodes, weights = road_top_node_weights(chain_mesh, x_m, contact_length_m, mesh.element_size_m)
			forces = np.zeros(mesh.n_dofs)
			np.add.at(forces, 2 * nodes, weights * load_vector[0])
			np.add.at(forces, 2 * nodes + 1, weights * load_vector[1])

			cases.append(LoadCase(vehicle_index, chain_index, x_m, mass_kg))
			nodal_force_columns.append(forces)


	return VehicleLoadCases(cases, np.column_stack(nodal_force_columns))
