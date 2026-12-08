##################################
# Conqu3red https://github.com/Conqu3red/PolyEditor/blob/master/editor.py 
# Edited by Ryan O'Mullan 
##################################

import math
from itertools import chain
from typing import *
from itertools import zip_longest
from dataclasses import dataclass
from pathlib import Path

TERRAIN_MAIN_WIDTH = 25.25
TERRAIN_SMALL_WIDTH = 4.0
TERRAIN_BASE_HEIGHT = 5.0
TERRAIN_BORDER_WIDTH = 2

#################################################
# Vector 
#################################################
Number = Union[int, float]

def is_iterable(value):
	return hasattr(value, "__iter__")

def is_dict(value):
	return hasattr(value, "items")

class Vector(Tuple[Number, ...]):
	"""A tuple with useful element-wise operations as well as point operations"""

	_keys = ("x", "y", "z", "w")

	def __new__(cls, *values: Union[Number, Dict[Any, Number], Iterable[Number]]) -> 'Vector':
		"""Create a new vector from a series of values or an iterable"""
		if len(values) > 0 and is_iterable(values[0]):
			if len(values) > 1:
				raise TypeError("Unexpected parameters after iterable in constructor")
			if is_dict(values[0]):
				return cls.from_dict(values[0])
			return super().__new__(Vector, values[0])
		return super().__new__(Vector, values)

	@classmethod
	def from_dict(cls, d: Dict[str, Number]) -> 'Vector':
		"""Returns a new vector in the format [x, y(, z(, w))]"""
		return Vector(d[cls._keys[i]] for i in range(min(len(d), len(cls._keys))))

	def __getattr__(self, name: str) -> Number:
		"""x, y, z, w"""
		try:
			return self[self._keys.index(name)]
		except (ValueError, IndexError):
			pass
		raise AttributeError(f"Vector of size {self.size} has no attribute '{name}'")

	def __getitem__(self, index: Union[int, str, slice]) -> Union[Number, 'Vector']:
		try:
			return Vector(res) if is_iterable(res := super().__getitem__(index)) else res
		except TypeError:
			pass
		return self.__getattr__(index)

	def __add__(self, other: Sequence[Number]) -> 'Vector':
		"""Element-wise addition"""
		return Vector(a + b for a, b in zip_longest(self, other, fillvalue=0))

	__radd__ = __add__

	def __sub__(self, other: Sequence[Number]) -> 'Vector':
		"""Element-wise substraction"""
		return Vector(a - b for a, b in zip_longest(self, other, fillvalue=0))

	def __rsub__(self, other: Sequence[Number]) -> 'Vector':
		"""Element-wise substraction (other - self)"""
		return Vector(b - a for a, b in zip_longest(self, other, fillvalue=0))

	def __mul__(self, other: Union[Number, Sequence[Number]]) -> 'Vector':
		"""Element-wise multiplication"""
		if is_iterable(other):
			return Vector(a * b for a, b in zip_longest(self, other, fillvalue=1))
		return Vector(a * other for a in self)

	__rmul__ = __mul__

	def __truediv__(self, other: Union[Number, Sequence[Number]]) -> 'Vector':
		"""Element-wise division"""
		if is_iterable(other):
			return Vector(a / b for a, b in zip_longest(self, other, fillvalue=1))
		return Vector(a / other for a in self)

	def __floordiv__(self, other: Union[Number, Sequence[Number]]) -> 'Vector':
		"""Element-wise floor division"""
		if is_iterable(other):
			return Vector(a // b for a, b in zip_longest(self, other, fillvalue=1))
		return Vector(a // other for a in self)

	def __mod__(self, other: Union[Number, Sequence[Number]]) -> 'Vector':
		"""Element-wise modulo"""
		if is_iterable(other):
			return Vector(a % b for a, b in zip_longest(self, other, fillvalue=1))
		return Vector(a % other for a in self)

	def __pow__(self, other: Union[Number, Sequence[Number]], mod=None) -> 'Vector':
		"""Element-wise exponentiation"""
		if is_iterable(other):
			return Vector(pow(a, b, mod) for a, b in zip_longest(self, other, fillvalue=1))
		return Vector(pow(a, other, mod) for a in self)

	def __matmul__(self, other):
		raise NotImplementedError("Cross product is left as an excercise for the reader :^)")

	__rmatmul__ = __matmul__

	@property
	def size(self):
		"""The number of items in this vector"""
		return len(self)

	def to_dict(self, base: Dict[str, Number] = None) -> Dict[str, Number]:
		"""Returns a dictionary in the format {x, y(, z(, w))}.
		If a base dictionary is provided, the values are written to it instead of a new dictionary"""
		base = base if base else {}
		for i in range(min(self.size, len(self._keys))):
			base[self._keys[i]] = self[i]
		return base

	def round(self) -> 'Vector':
		"""Returns a new vector with all values rounded to integers"""
		return Vector(round(a) for a in self)

	def flip_x(self, origin: Sequence[Number] = (0, 0), only_if=True):
		"""Returns a new vector with the y coordinate inverted"""
		return Vector(2 * origin[0] - self[0], self[1]) if only_if else self

	def flip_y(self, origin: Sequence[Number] = (0, 0), only_if=True):
		"""Returns a new vector with the y coordinate inverted"""
		return Vector(self[0], 2 * origin[1] - self[1]) if only_if else self

	def rotate(self, angle: float, origin: Sequence[Number] = (0, 0), deg=True) -> 'Vector':
		"""Rotate this point by a given angle counterclockwise in the Z axis"""
		if deg:
			angle = math.radians(angle)
		px, py = self[0] - origin[0], self[1] - origin[1]
		x = math.cos(angle) * px - math.sin(angle) * py + origin[0]
		y = math.sin(angle) * px + math.cos(angle) * py + origin[1]
		return Vector(x, y) if self.size == 2 else Vector(x, y, self[2])

	def flip(self, point: Sequence[Number], angle: float, deg=True):
		"""Flip this point along an axis defined by a point and an angle"""
		return self.rotate(-angle, point, deg).flip_x(point).rotate(angle, point, deg)


#################################################
# Layout components: anchors, vehicles, obstacles
#################################################
class LayoutObject:
	"""Acts as a wrapper for the dictionary that represents an object in the layout."""
	list_name: str = None

	def __init__(self, dictionary):
		self._dict = dictionary

	@property
	def dictionary(self) -> dict:
		return self._dict

	@property
	def pos(self) -> Vector:
		return Vector(self._dict["m_Pos"])
	@pos.setter
	def pos(self, value: Vector):
		value.to_dict(self._dict["m_Pos"])

	def __repr__(self):
		return f"{type(self).__name__}({self._dict!r})"

class Vehicle(LayoutObject):
    list_name = "m_Vehicles"
 
    @property
    def id(self) -> Optional[str]:
        return self._dict.get("m_Guid", self._dict.get("m_Id"))
 
    @property
    def prefab_name(self) -> Optional[str]:
        return self._dict.get("m_PrefabName")
 
    @property
    def display_name(self) -> Optional[str]:
        return self._dict.get("m_DisplayName")
 
    @property
    def target_speed(self) -> Optional[float]:
        return self._dict.get("m_TargetSpeed")
 
    @property
    def mass(self) -> Optional[float]:
        return self._dict.get("m_Mass")
 
    @property
    def rotation(self) -> Optional[Vector]:
        """Raw m_Rot (a quaternion x, y, z, w in the files I've seen)."""
        rot = self._dict.get("m_Rot")
        return Vector(rot) if rot is not None else None

class Obstacle(LayoutObject):
	"""Anything that blocks the placement of or breaks bridge components"""
	pass

class Anchor(LayoutObject):
	list_name = "m_Anchors"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def id(self) -> str:
		return self._dict["m_Guid"]
	@id.setter
	def id(self, value: str):
		self._dict["m_Guid"] = value



###############
# Obstacles
###############
class TerrainStretch(Obstacle):
	list_name = "m_TerrainStretches"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def flipped(self) -> bool:
		return self._dict["m_Flipped"]
	@flipped.setter
	def flipped(self, value: bool):
		self._dict["m_Flipped"] = value

	@property
	def width(self) -> float:
		return TERRAIN_MAIN_WIDTH if self._dict["m_TerrainIslandType"] == 0 else TERRAIN_SMALL_WIDTH

	@property
	def height(self) -> float:
		return TERRAIN_BASE_HEIGHT + self.pos.y

class WaterBlock(Obstacle):
	list_name = "m_WaterBlocks"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def width(self) -> float:
		return self._dict["m_Width"]
	@width.setter
	def width(self, value: float):
		self._dict["m_Width"] = value

	@property
	def height(self) -> float:
		return self._dict["m_Height"]
	@height.setter
	def height(self, value: float):
		self._dict["m_Height"] = value

class Platform(Obstacle):
	list_name = "m_Platforms"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def width(self) -> float:
		return self._dict["m_Width"]
	@width.setter
	def width(self, value: float):
		self._dict["m_Width"] = value

	@property
	def height(self) -> float:
		return self._dict["m_Height"]
	@height.setter
	def height(self, value: float):
		self._dict["m_Height"] = value

	@property
	def flipped(self) -> bool:
		return self._dict["m_Flipped"]
	@flipped.setter
	def flipped(self, value: bool):
		self._dict["m_Flipped"] = value

class Ramp(Obstacle):
	list_name = "m_Ramps"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def points(self) -> Tuple[Vector, ...]:
		return tuple(Vector(p) for p in self._dict["m_LinePoints"])
	@points.setter
	def points(self, values: Sequence[Vector]):
		self._dict["m_LinePoints"] = [p.to_dict() for p in values]

	@property
	def leg_height(self) -> float:
		return self._dict["m_Height"]
	@leg_height.setter
	def leg_height(self, value: float):
		self._dict["m_Height"] = value

	@property
	def hide_legs(self) -> bool:
		return self._dict["m_HideLegs"]
	@hide_legs.setter
	def hide_legs(self, value: bool):
		self._dict["m_HideLegs"] = value

class Pillar(Obstacle):
	list_name = "m_Pillars"

	def __init__(self, dictionary):
		super().__init__(dictionary)

	@property
	def height(self) -> float:
		return self._dict["m_Height"]
	@height.setter
	def height(self, value: float):
		self._dict["m_Height"] = value

class ZedAxisVehicle(Obstacle):
    """Kept separate from normal vehicles until we confirm what these do."""
    list_name = "m_ZedAxisVehicles"

OBSTACLE_CLASSES = [TerrainStretch, WaterBlock, Platform, Ramp, Pillar, ZedAxisVehicle]



#################################################
# Bridge components
#################################################
class Bridge:
	def __init__(self, layout: dict):
		self._dict = layout["m_Bridge"]

	@property
	def dictionary(self) -> dict:
		return self._dict

	@property
	def joints(self) -> Dict[str, Vector]:
		"""A dictionary of vertex IDs and their positions"""
		return {j["m_Guid"]: Vector(j["m_Pos"])[:2]
		        for j in chain(self._dict["m_BridgeJoints"], self._dict["m_Anchors"])}

	@property
	def non_anchor_joints(self):
		"""A dictionary of vertex IDs and their positions"""
		return {j["m_Guid"]: Vector(j["m_Pos"])[:2] for j in self._dict["m_BridgeJoints"]}

	@property
	def pieces(self) -> Tuple['BridgePiece']:
		"""A list of the bridge's pieces"""
		joints = self.joints
		return tuple(BridgePiece(p, joints) for p in self.pieces_raw)

	@property
	def pieces_raw(self) -> List[dict]:
		"""The raw list of piece dictionaries"""
		return self._dict["m_BridgeEdges"]

class BridgePiece:
	material_names = (
		None,
		"Road", "ReinforcedRoad", "Wood",
		"Steel", "Hydraulic", "Rope",
		"Cable", "8", "Spring"
	)
	material_colors = (
		None,
		(93, 67, 53), (175, 98, 31), (227, 176, 110),
		(186, 93, 97), (9, 102, 214), (143, 96, 23),
		(47, 47, 52), (0, 0, 0), (208, 175, 0)
	)
	material_widths = (
		None,
		0.16, 0.16, 0.10,
		0.14, 0.14, 0.08,
		0.06, 0.14, 0.16
	)

	def __init__(self, dictionary: dict, joints: dict):
		self._dict = dictionary
		self._joints = joints

	@property
	def material(self) -> int:
		"""The type of this piece, as a number"""
		return self._dict["m_Material"]

	@property
	def color(self) -> Tuple[int, int, int]:
		return self.material_colors[self.material]

	@property
	def base_width(self) -> int:
		return self.material_widths[self.material]

	@property
	def start_joint(self) -> str:
		"""Starting joint ID of this piece"""
		return self._dict["m_NodeA_Guid"]

	@property
	def end_joint(self) -> str:
		"""Ending joint ID of this piece"""
		return self._dict["m_NodeB_Guid"]

	@property
	def start(self) -> Vector:
		"""Starting vertex of this piece"""
		return self._joints[self.start_joint]

	@property
	def end(self) -> Vector:
		"""Ending vertex of this piece"""
		return self._joints[self.end_joint]

	def __repr__(self):
		return f"{type(self).__name__}({self._dict!r})"


@dataclass
class Level:
    raw: dict
    path: Optional[Path]
    anchors: List[Anchor]
    bridge: Bridge
    vehicles: List[Vehicle]
    obstacles: Dict[str, List[Obstacle]]  # keyed by list_name, e.g. "m_Platforms"
  
    def summary(self) -> str:
        obstacles = ", ".join(f"{k}={len(v)}" for k, v in self.obstacles.items()) or "none"
        return "\n".join([
            f"Level: {self.path.name if self.path else '<memory>'}",
            f"  anchors: {len(self.anchors)} "
            f"  bridge: {len(self.bridge.non_anchor_joints)} joints, {len(self.bridge.pieces_raw)} pieces",
            f"  vehicles: {len(self.vehicles)}",
            f"  obstacles: {obstacles}",
        ])