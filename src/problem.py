from dataclasses import dataclass

from fem import PlaneFemModel
from loads import build_vehicle_load_cases
from mesh import build_plane_mesh


@dataclass
class PlaneProblemSettings:
	road_thickness_m: float
	anchor_fixed_radius_m: float
	joint_tie_radius_m: float
	wood_youngs_modulus: float
	road_youngs_modulus: float
	wood_density_kg_per_m2: float
	road_density_kg_per_m: float
	poisson_ratio: float
	gravity_m_s2: tuple
	min_density: float
	snapshots_per_road: int
	dynamic_amplification: float
	vehicle_contact_length_m: float
	vehicle_mass_fallback_kg: float


@dataclass
class PlaneProblem:
	settings: PlaneProblemSettings
	mesh: object
	model: PlaneFemModel
	load_cases: object


def build_plane_problem(level, road_chains, anchor_positions_m, valid_region, element_size_m, settings):
	mesh = build_plane_mesh(
		road_chains, anchor_positions_m, valid_region, element_size_m,
		settings.road_thickness_m, settings.anchor_fixed_radius_m, settings.joint_tie_radius_m)

	model = PlaneFemModel(
		mesh,
		road_youngs_modulus = settings.road_youngs_modulus,
		wood_density_kg_per_m2 = settings.wood_density_kg_per_m2,
		road_density_kg_per_m = settings.road_density_kg_per_m,
		road_thickness_m = settings.road_thickness_m,
		poisson_ratio = settings.poisson_ratio,
		gravity_m_s2 = settings.gravity_m_s2,
		min_density = settings.min_density)

	load_cases = build_vehicle_load_cases(
		level, mesh,
		snapshots_per_road = settings.snapshots_per_road,
		dynamic_amplification = settings.dynamic_amplification,
		contact_length_m = settings.vehicle_contact_length_m,
		gravity_m_s2 = settings.gravity_m_s2,
		fallback_mass_kg = settings.vehicle_mass_fallback_kg)

	return PlaneProblem(settings, mesh, model, load_cases)
