import json
import sys
from pathlib import Path
from typing import Dict, List
from pbclasses import *

JSON_EXTENSION = ".layout.json"

def parse_level(path) -> Level:
    """Load a .layout.json (already converted with PolyConverter) into a Level."""

    path = Path(path)
    if not path.name.endswith(JSON_EXTENSION):
        raise ValueError(f"Expected a '{JSON_EXTENSION}' file, got '{path.name}'")
    if not path.is_file():
        raise FileNotFoundError(path)

    with open(path, encoding="utf-8-sig") as f:
        try:
            raw = json.load(f)
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"Invalid JSON in {path.name} (line {e.lineno}, column {e.colno})") from e

    if not isinstance(raw, dict):
        raise RuntimeError(f"{path.name} is not a level (top level is not an object)")

    try:
        raw.setdefault("m_Anchors", [])
        bridge_dict = raw.setdefault("m_Bridge", {})
        bridge_dict.setdefault("m_BridgeJoints", [])
        bridge_dict.setdefault("m_BridgeEdges", [])
        # Same trick as editor.py: the bridge shares the level's anchor list
        bridge_dict["m_Anchors"] = raw["m_Anchors"]

        anchors = [Anchor(d) for d in raw["m_Anchors"]]
        bridge = Bridge(raw)
        vehicles = [Vehicle(d) for d in (raw.get(Vehicle.list_name) or [])]

        obstacles: Dict[str, List[Obstacle]] = {}
        for cls in OBSTACLE_CLASSES:
            items = [cls(d) for d in (raw.get(cls.list_name) or [])]
            if items:
                obstacles[cls.list_name] = items

    except (KeyError, TypeError, AttributeError) as e:
        raise RuntimeError(f"{path.name} has an unexpected structure: {e!r}") from e

    return Level(raw, path, anchors, bridge, vehicles, obstacles)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python polylevel.py <level>.layout.json")
    lvl = parse_level(sys.argv[1])
    print(lvl.summary())
    print("\nTop-level keys:", ", ".join(lvl.raw))