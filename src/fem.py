import numpy as np
import scipy.sparse as sparse
import scipy.sparse.linalg as sparse_linalg

GAUSS_POINT = 1 / np.sqrt(3)


def quad_element_stiffness(element_width_m, element_height_m, poisson_ratio, thickness_m=1.0):
	"""8x8 stiffness of an axis-aligned 4-node bilinear plane-stress quad with E = 1 (scale by E per element).
	Node order is counter-clockwise from the lower left, dofs interleaved (ux, uy)."""
	constitutive = np.array([
		[1, poisson_ratio, 0],
		[poisson_ratio, 1, 0],
		[0, 0, (1 - poisson_ratio) / 2],
	]) / (1 - poisson_ratio ** 2)

	node_xi = np.array([-1, 1, 1, -1])
	node_eta = np.array([-1, -1, 1, 1])
	jacobian_determinant = element_width_m * element_height_m / 4

	stiffness = np.zeros((8, 8))
	for xi in (-GAUSS_POINT, GAUSS_POINT):
		for eta in (-GAUSS_POINT, GAUSS_POINT):
			shape_dx = 0.25 * node_xi * (1 + node_eta * eta) * 2 / element_width_m
			shape_dy = 0.25 * node_eta * (1 + node_xi * xi) * 2 / element_height_m

			strain_displacement = np.zeros((3, 8))
			strain_displacement[0, 0::2] = shape_dx
			strain_displacement[1, 1::2] = shape_dy
			strain_displacement[2, 0::2] = shape_dy
			strain_displacement[2, 1::2] = shape_dx

			stiffness += strain_displacement.T @ constitutive @ strain_displacement * jacobian_determinant * thickness_m
	return stiffness


def quad_element_mass(element_size_m):
	"""8x8 consistent mass of an axis-aligned 4-node quad with unit density, same node and dof order as the stiffness."""
	node_pattern = np.array([[4, 2, 1, 2], [2, 4, 2, 1], [1, 2, 4, 2], [2, 1, 2, 4]])
	return element_size_m ** 2 / 36 * np.kron(node_pattern, np.eye(2))


class PlaneFemModel:
	"""Wood cells (variable modulus and density) plus road cells (constant) on one PlaneMesh."""

	def __init__(self, mesh, road_youngs_modulus, wood_density_kg_per_m2, road_density_kg_per_m,
				road_thickness_m, poisson_ratio, gravity_m_s2, min_density):
		self.mesh = mesh
		self.min_density = min_density
		element_size_m = mesh.element_size_m
		gravity_m_s2 = np.asarray(gravity_m_s2, dtype=float)

		self.unit_stiffness = quad_element_stiffness(element_size_m, element_size_m, poisson_ratio)
		self.unit_mass = quad_element_mass(element_size_m)

		element_nodes = np.vstack([mesh.wood_element_nodes, mesh.road_element_nodes])
		self.element_dofs = (2 * element_nodes[:, :, None] + np.arange(2)).reshape(-1, 8)
		self.wood_element_dofs = self.element_dofs[:mesh.n_wood_elements]
		self.road_element_dofs = self.element_dofs[mesh.n_wood_elements:]

		self.fixed_dofs = mesh.fixed_dofs
		self.free_dofs = np.setdiff1d(np.arange(mesh.n_dofs), self.fixed_dofs)

		self.road_moduli = np.full(mesh.n_road_elements, road_youngs_modulus)

		# Each cell's weight is shared equally by its four nodes (consistent for a constant body force)
		wood_cell_mass_kg = wood_density_kg_per_m2 * element_size_m ** 2
		road_cell_mass_kg = road_density_kg_per_m / road_thickness_m * element_size_m ** 2
		self.wood_cell_gravity_load = np.tile(wood_cell_mass_kg * gravity_m_s2 / 4, 4)
		road_cell_gravity_load = np.tile(road_cell_mass_kg * gravity_m_s2 / 4, 4)

		self.road_self_weight = np.bincount(
			self.road_element_dofs.ravel(),
			weights = np.tile(road_cell_gravity_load, mesh.n_road_elements),
			minlength = mesh.n_dofs)

		self._matrix_rows = np.repeat(self.element_dofs, 8, axis=1).ravel()
		self._matrix_cols = np.tile(self.element_dofs, (1, 8)).ravel()

	def weight_fraction(self, density):
		"""Self weight fraction of a wood cell; offset so it is exactly zero at the minimum density."""
		return np.clip((density - self.min_density) / (1 - self.min_density), 0, 1)

	def weight_fraction_derivative(self):
		return 1 / (1 - self.min_density)

	def wood_self_weight(self, wood_density):
		cell_loads = self.weight_fraction(wood_density)[:, None] * self.wood_cell_gravity_load[None, :]
		return np.bincount(self.wood_element_dofs.ravel(), weights=cell_loads.ravel(), minlength=self.mesh.n_dofs)

	def assemble_stiffness(self, wood_moduli):
		element_moduli = np.concatenate([wood_moduli, self.road_moduli])
		values = (element_moduli[:, None, None] * self.unit_stiffness[None, :, :]).ravel()
		return sparse.coo_matrix((values, (self._matrix_rows, self._matrix_cols)),
								shape=(self.mesh.n_dofs, self.mesh.n_dofs)).tocsr()

	def squared_l2_norm(self, fields):
		"""Integral of |u|^2 over every wood and road element, summed over the columns of fields."""
		fields = fields.reshape(len(fields), -1)
		total = 0.0
		for case in range(fields.shape[1]):
			element_values = fields[self.element_dofs, case]
			total += np.sum((element_values @ self.unit_mass) * element_values)
		return total

	def solve(self, wood_moduli, wood_density, vehicle_forces):
		"""Returns (displacements, total_forces), both (n_dofs, n_cases)."""
		stiffness = self.assemble_stiffness(wood_moduli)
		static_forces = self.road_self_weight + self.wood_self_weight(wood_density)
		total_forces = vehicle_forces + static_forces[:, None]

		free = self.free_dofs
		free_stiffness = stiffness[free][:, free].tocsc()
		factorization = sparse_linalg.splu(
			free_stiffness,
			permc_spec = "MMD_AT_PLUS_A",
			diag_pivot_thresh = 0.0,
			options = dict(SymmetricMode=True))

		displacements = np.zeros_like(total_forces)
		displacements[free] = factorization.solve(total_forces[free])
		return displacements, total_forces