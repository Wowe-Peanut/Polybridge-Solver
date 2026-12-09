from collections import defaultdict
from dataclasses import dataclass

import numpy as np

ROAD_MATERIAL_IDS = (1, 2)		# Road, ReinforcedRoad
LATTICE_TOLERANCE = 1e-6


###################################
# Valid region
###################################

@dataclass
class ValidRegion:
	x_min_m: float
	x_max_m: float
	y_min_m: float
	y_max_m: float


def compute_valid_region(anchor_positions_m, margins_m, snap_size_m, required_points_m=None):
	"""Anchor bounding box grown by (right, left, up, down) margins, then snapped outward to the lattice.
	Grown further if needed so every point in required_points_m (road joints) is inside."""
	margin_right_m, margin_left_m, margin_up_m, margin_down_m = margins_m

	x_min_m = anchor_positions_m[:, 0].min() - margin_left_m
	x_max_m = anchor_positions_m[:, 0].max() + margin_right_m
	y_min_m = anchor_positions_m[:, 1].min() - margin_down_m
	y_max_m = anchor_positions_m[:, 1].max() + margin_up_m

	if required_points_m is not None:
		x_min_m = min(x_min_m, required_points_m[:, 0].min())
		x_max_m = max(x_max_m, required_points_m[:, 0].max())
		y_min_m = min(y_min_m, required_points_m[:, 1].min())
		y_max_m = max(y_max_m, required_points_m[:, 1].max())

	return ValidRegion(
		x_min_m = np.floor(x_min_m / snap_size_m + LATTICE_TOLERANCE) * snap_size_m,
		x_max_m = np.ceil(x_max_m / snap_size_m - LATTICE_TOLERANCE) * snap_size_m,
		y_min_m = np.floor(y_min_m / snap_size_m + LATTICE_TOLERANCE) * snap_size_m,
		y_max_m = np.ceil(y_max_m / snap_size_m - LATTICE_TOLERANCE) * snap_size_m,
	)


###################################
# Road chains
###################################

@dataclass
class RoadChain:
	"""One connected road, stored as an x-monotone polyline through its joints."""
	joint_positions_m: np.ndarray	# (n_joints, 2), sorted by x

	@property
	def x_start_m(self):
		return self.joint_positions_m[0, 0]

	@property
	def x_end_m(self):
		return self.joint_positions_m[-1, 0]

	def height_at(self, x_m):
		return np.interp(x_m, self.joint_positions_m[:, 0], self.joint_positions_m[:, 1])

	def slope_angle_at(self, x_m):
		joint_x_m = self.joint_positions_m[:, 0]
		segment_index = np.clip(np.searchsorted(joint_x_m, x_m, side="right") - 1, 0, len(joint_x_m) - 2)
		delta = self.joint_positions_m[segment_index + 1] - self.joint_positions_m[segment_index]
		return np.arctan2(delta[..., 1], delta[..., 0])

	def distance_to_joints_m(self, position_m):
		return np.linalg.norm(self.joint_positions_m - np.asarray(position_m), axis=1).min()


def extract_road_chains(level):
	joint_positions = level.bridge.joints
	road_pieces = [piece for piece in level.bridge.pieces if piece.material in ROAD_MATERIAL_IDS]
	if not road_pieces:
		raise ValueError("Level has no road pieces in its bridge")

	parent = {}

	def find_root(joint_id):
		parent.setdefault(joint_id, joint_id)
		while parent[joint_id] != joint_id:
			parent[joint_id] = parent[parent[joint_id]]
			joint_id = parent[joint_id]
		return joint_id

	for piece in road_pieces:
		parent[find_root(piece.start_joint)] = find_root(piece.end_joint)

	joint_ids_by_root = defaultdict(set)
	for joint_id in list(parent):
		joint_ids_by_root[find_root(joint_id)].add(joint_id)

	edges_by_root = defaultdict(set)
	for piece in road_pieces:
		edges_by_root[find_root(piece.start_joint)].add(frozenset((piece.start_joint, piece.end_joint)))

	road_chains = []
	for root, joint_ids in joint_ids_by_root.items():
		ordered_ids = sorted(joint_ids, key=lambda joint_id: joint_positions[joint_id][0])
		consecutive_edges = {frozenset(pair) for pair in zip(ordered_ids[:-1], ordered_ids[1:])}
		positions_m = np.array([tuple(joint_positions[joint_id]) for joint_id in ordered_ids], dtype=float)

		if consecutive_edges != edges_by_root[root] or np.any(np.diff(positions_m[:, 0]) < LATTICE_TOLERANCE):
			raise NotImplementedError(
				"Road chains must be a single path with strictly increasing x (no branches, loops, or vertical roads)")
		road_chains.append(RoadChain(positions_m))

	return sorted(road_chains, key=lambda chain: chain.x_start_m)


###################################
# Plane mesh
###################################

@dataclass
class RoadChainMesh:
	chain: RoadChain
	column_left_x_m: np.ndarray		# (n_columns,) x of each road column's left edge
	top_left_nodes: np.ndarray		# (n_columns,) node ids on the road surface
	top_right_nodes: np.ndarray
	joint_nodes: np.ndarray			# (n_joints,) node id nearest each road joint


@dataclass
class PlaneMesh:
	element_size_m: float
	cells_x: int
	cells_y: int
	valid_region: ValidRegion
	node_coordinates_m: np.ndarray	# wood nodes first (row-major, y rows), then road-only nodes
	n_wood_nodes: int
	wood_element_nodes: np.ndarray	# (cells_y * cells_x, 4), counter-clockwise from lower left
	road_element_nodes: np.ndarray	# (n_road_elements, 4)
	road_chain_meshes: list
	fixed_node_mask: np.ndarray		# (n_nodes,)
	design_cell_mask: np.ndarray	# (cells_y, cells_x), False for cells fully inside an anchor support
	anchor_positions_m: np.ndarray
	road_node_id_by_key: dict		# global lattice (ix, iy) -> node id, for every road node

	@property
	def n_nodes(self):
		return len(self.node_coordinates_m)

	@property
	def n_dofs(self):
		return 2 * self.n_nodes

	@property
	def n_wood_elements(self):
		return len(self.wood_element_nodes)

	@property
	def n_road_elements(self):
		return len(self.road_element_nodes)

	@property
	def fixed_dofs(self):
		fixed_nodes = np.flatnonzero(self.fixed_node_mask)
		return np.sort(np.concatenate([2 * fixed_nodes, 2 * fixed_nodes + 1]))


def lattice_index(value_m, element_size_m):
	index = value_m / element_size_m
	if abs(index - round(index)) > LATTICE_TOLERANCE:
		raise ValueError(f"{value_m} m is not a multiple of the element size {element_size_m} m")
	return int(round(index))


def build_road_cells(road_chains, element_size_m, road_thickness_m):
	"""Road quads as columns of cells hanging below the road line, plus each column's surface height."""
	rows_per_column = max(1, int(round(road_thickness_m / element_size_m)))
	road_cells = []
	column_info = []

	for chain in road_chains:
		first_column = int(round(chain.x_start_m / element_size_m))
		last_column = int(round(chain.x_end_m / element_size_m))
		columns = np.arange(first_column, last_column)
		if len(columns) == 0:
			raise ValueError("A road chain is shorter than one element")

		column_centers_m = (columns + 0.5) * element_size_m
		surface_rows = np.rint(chain.height_at(column_centers_m) / element_size_m).astype(int)
		top_cell_rows = surface_rows - 1
		bottom_cell_rows = surface_rows - rows_per_column

		# Neighbouring columns must share at least one row of cells or the road would only hinge at a corner
		for _ in range(len(columns)):
			changed = False
			for k in range(len(columns) - 1):
				lower_top_row = min(top_cell_rows[k], top_cell_rows[k + 1])
				higher_bottom_row = max(bottom_cell_rows[k], bottom_cell_rows[k + 1])
				if higher_bottom_row > lower_top_row:
					higher_column = k if bottom_cell_rows[k] > bottom_cell_rows[k + 1] else k + 1
					bottom_cell_rows[higher_column] = lower_top_row
					changed = True
			if not changed:
				break

		for column, bottom_row, top_row in zip(columns, bottom_cell_rows, top_cell_rows):
			road_cells.extend((int(column), int(row)) for row in range(bottom_row, top_row + 1))
		column_info.append((chain, columns, surface_rows))

	return road_cells, column_info


def build_plane_mesh(road_chains, anchor_positions_m, valid_region, element_size_m, road_thickness_m,
					anchor_fixed_radius_m, joint_tie_radius_m):
	h = element_size_m
	ix_min = lattice_index(valid_region.x_min_m, h)
	ix_max = lattice_index(valid_region.x_max_m, h)
	iy_min = lattice_index(valid_region.y_min_m, h)
	iy_max = lattice_index(valid_region.y_max_m, h)
	cells_x = ix_max - ix_min
	cells_y = iy_max - iy_min

	# Wood grid
	node_ix, node_iy = np.meshgrid(np.arange(ix_min, ix_max + 1), np.arange(iy_min, iy_max + 1))
	wood_node_coordinates_m = np.column_stack([node_ix.ravel() * h, node_iy.ravel() * h])
	n_wood_nodes = len(wood_node_coordinates_m)

	cell_i, cell_j = np.meshgrid(np.arange(cells_x), np.arange(cells_y))
	lower_left = (cell_j * (cells_x + 1) + cell_i).ravel()
	wood_element_nodes = np.column_stack([lower_left, lower_left + 1, lower_left + cells_x + 2, lower_left + cells_x + 1])

	def wood_node_id(ix, iy):
		if not (ix_min <= ix <= ix_max and iy_min <= iy <= iy_max):
			raise ValueError("A road node that must tie to the wood grid is outside the valid region")
		return (iy - iy_min) * (cells_x + 1) + (ix - ix_min)

	# Road quads: own nodes everywhere except the node nearest each joint, which is shared with the wood grid
	road_cells, column_info = build_road_cells(road_chains, h, road_thickness_m)
	road_lattice_keys = sorted({(i + di, j + dj) for i, j in road_cells for di in (0, 1) for dj in (0, 1)})
	road_key_array = np.array(road_lattice_keys, dtype=float)

	tied_keys = set()
	nearest_key_by_joint = []
	for chain in road_chains:
		for joint_position_m in chain.joint_positions_m:
			offset_m = road_key_array * h - joint_position_m
			nearest = int(np.argmin(np.linalg.norm(offset_m, axis=1)))
			in_patch = ((np.abs(offset_m[:, 0]) <= joint_tie_radius_m + LATTICE_TOLERANCE)
						& (offset_m[:, 1] >= -road_thickness_m - LATTICE_TOLERANCE)
						& (offset_m[:, 1] <= joint_tie_radius_m + LATTICE_TOLERANCE))
			in_patch[nearest] = True
			tied_keys.update(road_lattice_keys[index] for index in np.flatnonzero(in_patch))
			nearest_key_by_joint.append(road_lattice_keys[nearest])

	node_id_by_key = {}
	road_only_coordinates_m = []
	next_node_id = n_wood_nodes
	for key in road_lattice_keys:
		if key in tied_keys:
			node_id_by_key[key] = wood_node_id(*key)
		else:
			node_id_by_key[key] = next_node_id
			road_only_coordinates_m.append((key[0] * h, key[1] * h))
			next_node_id += 1

	node_coordinates_m = np.vstack([wood_node_coordinates_m, np.array(road_only_coordinates_m).reshape(-1, 2)])

	road_element_nodes = np.array([
		[node_id_by_key[(i, j)], node_id_by_key[(i + 1, j)], node_id_by_key[(i + 1, j + 1)], node_id_by_key[(i, j + 1)]]
		for i, j in road_cells
	], dtype=int)

	road_chain_meshes = []
	joint_counter = 0
	for chain, columns, surface_rows in column_info:
		n_joints = len(chain.joint_positions_m)
		chain_joint_keys = nearest_key_by_joint[joint_counter:joint_counter + n_joints]
		joint_counter += n_joints
		road_chain_meshes.append(RoadChainMesh(
			chain = chain,
			column_left_x_m = columns * h,
			top_left_nodes = np.array([node_id_by_key[(int(i), int(row))] for i, row in zip(columns, surface_rows)]),
			top_right_nodes = np.array([node_id_by_key[(int(i) + 1, int(row))] for i, row in zip(columns, surface_rows)]),
			joint_nodes = np.array([node_id_by_key[key] for key in chain_joint_keys]),
		))

	# Supports: wood nodes inside a square patch around each anchor
	fixed_node_mask = np.zeros(len(node_coordinates_m), dtype=bool)
	wood_coordinates_m = node_coordinates_m[:n_wood_nodes]
	for anchor_position_m in anchor_positions_m:
		offset_m = np.abs(wood_coordinates_m - anchor_position_m)
		fixed_node_mask[:n_wood_nodes] |= np.all(offset_m <= anchor_fixed_radius_m + LATTICE_TOLERANCE, axis=1)

	design_cell_mask = ~np.all(fixed_node_mask[wood_element_nodes], axis=1).reshape(cells_y, cells_x)

	return PlaneMesh(
		element_size_m = h,
		cells_x = cells_x,
		cells_y = cells_y,
		valid_region = valid_region,
		node_coordinates_m = node_coordinates_m,
		n_wood_nodes = n_wood_nodes,
		wood_element_nodes = wood_element_nodes,
		road_element_nodes = road_element_nodes,
		road_chain_meshes = road_chain_meshes,
		fixed_node_mask = fixed_node_mask,
		design_cell_mask = design_cell_mask,
		anchor_positions_m = np.asarray(anchor_positions_m),
		road_node_id_by_key = node_id_by_key,
	)