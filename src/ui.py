import sys
import pygame
import numpy as np
from pathlib import Path
from parser import parse_level
from pbclasses import *

BACKGROUND = (43, 70, 104)
BLACK = (0, 0, 0) 
WHITE = (255, 255, 255)
WATER = (90, 170, 255)

JOINT_COLOR = WHITE
JOINT_RADIUS = 0.1

ANCHOR_COLOR = (255, 0, 0)
ANCHOR_RADIUS = 0.1

STARTING_ZOOM = 50


def render(screen, level, camera_pos, zoom):
    w, h = screen.get_size()
    world_to_screen = lambda x, y: (round(w / 2 + (x - camera_pos[0]) * zoom), round(h / 2 - (y - camera_pos[1]) * zoom))
    
    screen.fill(BACKGROUND)

    # Terrain 
    for terrain in level.obstacles.get("m_TerrainStretches", []):
        if terrain.width == TERRAIN_MAIN_WIDTH:
            left = terrain.pos.x - (0 if terrain.flipped else terrain.width)
        else:
            left = terrain.pos.x - terrain.width / 2 * (-1 if terrain.flipped else 1)
        x, y = world_to_screen(left, terrain.height)
        pygame.draw.rect(screen, WHITE, (x, y, round(terrain.width * zoom), round(terrain.height * zoom)), 2)

    # Water
    for wb in level.obstacles.get("m_WaterBlocks", []):
        pygame.draw.line(screen, WATER, world_to_screen(wb.pos.x - wb.width / 2, wb.height),
                         world_to_screen(wb.pos.x + wb.width / 2, wb.height), 2)

    # Bridge
    for p in level.bridge.pieces:
        a, b = p.start, p.end
        pygame.draw.line(screen, p.color, world_to_screen(*a), world_to_screen(*b), max(1, round(zoom * p.base_width)))
    for j in level.bridge.non_anchor_joints.values():
        pygame.draw.circle(screen, JOINT_COLOR, world_to_screen(*j), max(2, round(zoom * JOINT_RADIUS)))

    # Anchors
    for anchor in level.anchors:
        pygame.draw.circle(screen, ANCHOR_COLOR, world_to_screen(anchor.pos[0], anchor.pos[1]), max(2, round(zoom * ANCHOR_RADIUS)))
    

def main(path):
    
    level = parse_level(path)
    
    pygame.init()
    screen = pygame.display.set_mode((1200, 600), pygame.RESIZABLE)
    pygame.display.set_caption(Path(path).name)
    clock = pygame.time.Clock()

    camera_pos = np.mean([a.pos for a in level.anchors], axis=0) 
    zoom = STARTING_ZOOM

    while True:
        for e in pygame.event.get():

            # Close window
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return

            # Zoom             
            if e.type == pygame.MOUSEWHEEL:
                zoom = max(4, min(400, zoom * 1.1 ** e.y))

            # Pan
            if e.type == pygame.MOUSEMOTION and e.buttons[0]:
                cx -= e.rel[0] / zoom
                cy += e.rel[1] / zoom
        
        render(screen, level, camera_pos, zoom)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python pbview.py <level>.layout.json")
    main(sys.argv[1])