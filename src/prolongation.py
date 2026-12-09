import numpy as np
import scipy.sparse as sparse


def interpolation_matrix_1d(coarse_cells, refinement_factor):
	fine_nodes = np.arange(coarse_cells * refinement_factor + 1)
	coarse_index = np.minimum(fine_nodes // refinement_factor, coarse_cells - 1)
	local_coordinate = (fine_nodes - coarse_index * refinement_factor) / refinement_factor

	return sparse.coo_matrix(
		(np.concatenate([1 - local_coordinate, local_coordinate]),
		(np.concatenate([fine_nodes, fine_nodes]), np.concatenate([coarse_index, coarse_index + 1]))),
		shape = (len(fine_nodes), coarse_cells + 1)).tocsr()


def find_containing_road_cell(fine_ix, fine_iy, refinement_factor, coarse_road_cells):
	coarse_ix, coarse_iy = fine_ix // refinement_factor, fine_iy // refinement_factor
	candidates = [(coarse_ix, coarse_iy)]
	on_vertical_line = fine_ix % refinement_factor == 0
	on_horizontal_line = fine_iy % refinement_factor == 0
	if on_vertical_line:
		candidates.append((coarse_ix - 1, coarse_iy))
	if on_horizontal_line:
		candidates.append((coarse_ix, coarse_iy - 1))
	if on_vertical_line and on_horizontal_line:
		candidates.append((coarse_ix - 1, coarse_iy - 1))

	for candidate in candidates:
		if candidate in coarse_road_cells:
			return candidate
	raise ValueError("A fine road node lies outside the coarse road cells, so the meshes are not nested "
					"(sloped roads are staircased differently at each element size)")


def build_prolongation(coarse_mesh, fine_mesh):
	"""Sparse operator taking a coarse dof vector to the fine mesh by exact bilinear interpolation, layer by layer.
	Exact because every coarse quad is a union of fine quads, so the fine space contains the coarse one."""
	factor = coarse_mesh.element_size_m / fine_mesh.element_size_m
	refinement_factor = int(round(factor))
	if abs(factor - refinement_factor) > 1e-9 or refinement_factor < 1:
		raise ValueError("Fine element size must divide the coarse element size")
	if fine_mesh.cells_x != coarse_mesh.cells_x * refinement_factor or fine_mesh.cells_y != coarse_mesh.cells_y * refinement_factor:
		raise ValueError("Meshes cover different valid regions")

	wood_operator = sparse.kron(
		interpolation_matrix_1d(coarse_mesh.cells_y, refinement_factor),
		interpolation_matrix_1d(coarse_mesh.cells_x, refinement_factor))
	coarse_road_only_nodes = coarse_mesh.n_nodes - coarse_mesh.n_wood_nodes
	wood_operator = sparse.hstack([wood_operator, sparse.csr_matrix((fine_mesh.n_wood_nodes, coarse_road_only_nodes))])

	coarse_key_by_node = {node: key for key, node in coarse_mesh.road_node_id_by_key.items()}
	coarse_road_cells = {coarse_key_by_node[node] for node in coarse_mesh.road_element_nodes[:, 0]}

	rows, columns, weights = [], [], []
	for (fine_ix, fine_iy), fine_node in fine_mesh.road_node_id_by_key.items():
		if fine_node < fine_mesh.n_wood_nodes:
			continue		# Welded to the wood grid, interpolated with it

		cell_ix, cell_iy = find_containing_road_cell(fine_ix, fine_iy, refinement_factor, coarse_road_cells)
		xi = (fine_ix - cell_ix * refinement_factor) / refinement_factor
		eta = (fine_iy - cell_iy * refinement_factor) / refinement_factor
		corner_keys = [(cell_ix, cell_iy), (cell_ix + 1, cell_iy), (cell_ix + 1, cell_iy + 1), (cell_ix, cell_iy + 1)]
		corner_weights = [(1 - xi) * (1 - eta), xi * (1 - eta), xi * eta, (1 - xi) * eta]

		for corner_key, corner_weight in zip(corner_keys, corner_weights):
			rows.append(fine_node - fine_mesh.n_wood_nodes)
			columns.append(coarse_mesh.road_node_id_by_key[corner_key])
			weights.append(corner_weight)

	road_operator = sparse.coo_matrix(
		(weights, (rows, columns)),
		shape = (fine_mesh.n_nodes - fine_mesh.n_wood_nodes, coarse_mesh.n_nodes)).tocsr()

	node_operator = sparse.vstack([wood_operator, road_operator]).tocsr()
	return sparse.kron(node_operator, sparse.identity(2)).tocsr()