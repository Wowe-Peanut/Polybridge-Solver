"""
Poly Bridge-style bridge visualizer (pygame) drawn over a level screenshot.
Visualization only: no physics, no editing.

    from bridge_viewer import visualize_bridge, ROAD, METAL, WOOD, TOP_LEFT, TOP_RIGHT

    nodes = [TOP_LEFT, (4, 0), TOP_RIGHT, (4, 2)]
    edges = [
        (0, 1, ROAD), (1, 2, ROAD),     # (node_1, node_2, material)
        (0, 3, METAL), (3, 2, METAL),
        (1, 3, WOOD),
    ]
    visualize_bridge(nodes, edges)

Conventions
    nodes[i] = (x, y) in world units (one unit = one grid cell of the level image).
    World (0, 0) is the centre of the TOP-LEFT red anchor, +x is right, +y is UP.
    The four red anchors of this level are exported as TOP_LEFT, TOP_RIGHT,
    BOTTOM_LEFT and BOTTOM_RIGHT, so a bridge can reference them directly.
    edges = [(i, j, material), ...] with material in {"road", "metal", "wood"}.
    Press ESC or close the window to quit.

Put Polybridge_level.png next to this file (or pass background="path/to/it.png").
Requires: pip install pygame   (pygame-ce works too)
"""

import math
import os

import pygame
import numpy as np

ROAD = "road"
METAL = "metal"
WOOD = "wood"

# ----------------------------------------------------------------------------
# Level calibration (measured from Polybridge_level.png, 2559 x 1438)
# ----------------------------------------------------------------------------
BACKGROUND_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Polybridge level.png")

ORIGIN_PX = (959.5, 1047.5)   # image pixel of world (0, 0): centre of the top-left red anchor
PX_PER_UNIT = 80.0            # image pixels per world unit (one grid cell)
CROP = (0, 72, 2559, 1282)    # (x, y, w, h) of the image to show; strips the game's toolbars

TOP_LEFT = (0.0, 0.0)         # the four red fixed anchors, in world units
TOP_RIGHT = (8.0, 0.0)
BOTTOM_LEFT = (0.0, -2.0)
BOTTOM_RIGHT = (8.0, -2.0)

LETTERBOX = (20, 20, 24)      # shown if the window aspect ratio differs from the image

# ----------------------------------------------------------------------------
# Look & feel (tweak freely)
# ----------------------------------------------------------------------------
# width   : beam thickness in world units
# min_px  : minimum on-screen thickness, so beams stay visible in small windows
MATERIALS = {
    WOOD:  {"fill": (226, 188, 120), "outline": (122, 86, 44),  "width": 0.10, "min_px": 3.0},
    METAL: {"fill": (214, 84, 84),   "outline": (110, 34, 40),  "width": 0.13, "min_px": 3.5},
    ROAD:  {"fill": (156, 112, 76),  "outline": (72, 46, 30),   "width": 0.24, "min_px": 6.0},
}
DRAW_ORDER = (WOOD, METAL, ROAD)  # later entries are drawn on top

JOINT_FILL = (245, 245, 240)
JOINT_OUTLINE = (60, 50, 50)
JOINT_RADIUS = 0.08      # world units
JOINT_MIN_PX = 5.5
OUTLINE_PX = 2.0

SUPERSAMPLE = 2          # draw beams at 2x and downscale for smooth edges
_EDGE_RGB = (70, 50, 40)  # colour of fully transparent pixels in the beam layer (avoids light fringes)


# ----------------------------------------------------------------------------
# Input handling
# ----------------------------------------------------------------------------
def _prepare(nodes, edges):
    """Validate input and normalise it to plain floats / ints / lowercase strings."""
    nodes = [(float(x), float(y)) for x, y in nodes]

    clean = []
    for i, edge in enumerate(edges):
        try:
            a, b, material = edge
        except (TypeError, ValueError):
            raise ValueError(f"edge {i} must be (node_1, node_2, material), got {edge!r}") from None

        material = str(material).strip().lower()
        if material not in MATERIALS:
            raise ValueError(f"edge {i}: unknown material {material!r} (use 'road', 'metal' or 'wood')")

        a, b = int(a), int(b)
        for n in (a, b):
            if not 0 <= n < len(nodes):
                raise ValueError(f"edge {i} references node {n}, but there are only {len(nodes)} nodes")
        clean.append((a, b, material))

    return nodes, clean


# ----------------------------------------------------------------------------
# View: world units -> window pixels (background is letterboxed, never stretched)
# ----------------------------------------------------------------------------
class _View:
    def __init__(self, window_size, crop):
        W, H = window_size
        self.crop = crop
        _, _, cw, ch = crop
        self.k = min(W / cw, H / ch)                 # image px -> window px
        self.dw = max(1, round(cw * self.k))         # size of the drawn background
        self.dh = max(1, round(ch * self.k))
        self.ox = (W - self.dw) // 2                 # letterbox offset
        self.oy = (H - self.dh) // 2

    @property
    def px_per_unit(self):
        return PX_PER_UNIT * self.k

    def to_screen(self, p):
        ix = ORIGIN_PX[0] + p[0] * PX_PER_UNIT
        iy = ORIGIN_PX[1] - p[1] * PX_PER_UNIT
        return (self.ox + (ix - self.crop[0]) * self.k,
                self.oy + (iy - self.crop[1]) * self.k)


# ----------------------------------------------------------------------------
# Rendering
# ----------------------------------------------------------------------------
def _beam_quad(p1, p2, half_width):
    """Rectangle (4 corners) around the segment p1-p2, or None if it has no length."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return None
    nx, ny = -dy / length * half_width, dx / length * half_width
    return [
        (p1[0] + nx, p1[1] + ny),
        (p2[0] + nx, p2[1] + ny),
        (p2[0] - nx, p2[1] - ny),
        (p1[0] - nx, p1[1] - ny),
    ]


def _render_frame(background, crop, nodes, edges, size):
    """Compose the level image and the bridge into one Surface of the given size."""
    W, H = size
    view = _View(size, crop)
    ss = SUPERSAMPLE

    frame = pygame.Surface((W, H), 0, 32)
    frame.fill(LETTERBOX)
    frame.blit(pygame.transform.smoothscale(background, (view.dw, view.dh)), (view.ox, view.oy))

    # Bridge goes on a transparent 2x layer, then gets smoothed down onto the frame.
    layer = pygame.Surface((W * ss, H * ss), pygame.SRCALPHA, 32)
    layer.fill((*_EDGE_RGB, 0))

    def S(p):
        x, y = view.to_screen(p)
        return (x * ss, y * ss)

    outline = OUTLINE_PX * ss
    unit = view.px_per_unit * ss

    for material in DRAW_ORDER:
        spec = MATERIALS[material]
        thickness = max(spec["width"] * unit, spec["min_px"] * ss)
        for a, b, m in edges:
            if m != material:
                continue
            p1, p2 = S(nodes[a]), S(nodes[b])
            outer = _beam_quad(p1, p2, thickness / 2 + outline)
            inner = _beam_quad(p1, p2, thickness / 2)
            if outer is None:
                continue
            pygame.draw.polygon(layer, spec["outline"], outer)
            pygame.draw.polygon(layer, spec["fill"], inner)

    radius = max(JOINT_RADIUS * unit, JOINT_MIN_PX * ss)
    for p in nodes:
        c = S(p)
        pygame.draw.circle(layer, JOINT_OUTLINE, c, radius)
        pygame.draw.circle(layer, JOINT_FILL, c, radius - outline)

    frame.blit(pygame.transform.smoothscale(layer, (W, H)), (0, 0))
    return frame


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------
def visualize_bridge(
    nodes,
    edges,
    title="Bridge viewer",
    window_size=None,
    background=BACKGROUND_PATH,
    y_up=True,
):
    """
    Open a window showing the bridge over the level image. Blocks until closed.

    nodes : list of (x, y); nodes[i] is the position of joint i, in world units.
    edges : list of (node_1, node_2, material), material in {"road", "metal", "wood"}.
    y_up  : True if +y is up (default); False if your y axis points down.
    window_size : (w, h); default fits the level image at a sensible size.
    """
    nodes, edges = _prepare(nodes, edges)
    if not y_up:
        nodes = [(x, -y) for x, y in nodes]

    pygame.init()
    pygame.display.set_mode((16, 16))  # a display must exist before convert(); resized below

    try:
        image = pygame.image.load(background).convert()
    except (FileNotFoundError, pygame.error) as err:
        raise FileNotFoundError(
            f"Could not load background image {background!r}. Put Polybridge_level.png next to "
            f"bridge_viewer.py or pass background='path/to/Polybridge_level.png'. ({err})"
        ) from None

    crop_rect = pygame.Rect(CROP).clip(image.get_rect())
    crop = (crop_rect.x, crop_rect.y, crop_rect.w, crop_rect.h)
    background_surface = image.subsurface(crop_rect).copy()

    if window_size is None:
        k0 = min(1280 / crop[2], 720 / crop[3], 1.0)
        window_size = (round(crop[2] * k0), round(crop[3] * k0))

    pygame.display.set_mode(window_size, pygame.RESIZABLE)
    clock = pygame.time.Clock()

    frame, frame_size = None, None
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen = pygame.display.get_surface()
        size = screen.get_size()
        if size != frame_size and min(size) > 0:  # first frame, or window was resized
            frame = _render_frame(background_surface, crop, nodes, edges, size)
            frame_size = size

        if frame is not None:
            screen.blit(frame, (0, 0))
            pygame.display.flip()
        clock.tick(30)

    pygame.quit()


# ----------------------------------------------------------------------------
# Demo: a Pratt truss spanning the two top red anchors
# ----------------------------------------------------------------------------
def make_bridge(left=TOP_LEFT, right=TOP_RIGHT, panels=4, height=2.0):
    """
    Road along the bottom chord from `left` to `right` (the two anchors),
    metal top chord, end posts and diagonals, wood verticals.
    """
    x0, y0 = left
    panel_width = (right[0] - left[0]) / panels
    nodes, edges = [], []

    bottom = []
    for i in range(panels + 1):
        nodes.append((x0 + i * panel_width, y0))
        bottom.append(len(nodes) - 1)
    nodes[bottom[0]] = tuple(left)        # make the end joints exactly the anchor positions
    nodes[bottom[-1]] = tuple(right)

    top = {}  # keyed by panel-point index 1..panels-1
    for i in range(1, panels):
        nodes.append((x0 + i * panel_width, y0 + height))
        top[i] = len(nodes) - 1

    for i in range(panels):                                   # deck
        edges.append((bottom[i], bottom[i + 1], ROAD))
    edges.append((bottom[0], top[1], WOOD))                  # end posts
    edges.append((bottom[panels], top[panels - 1], WOOD))
    for i in range(1, panels - 1):                            # top chord
        edges.append((top[i], top[i + 1], WOOD))
    for i in range(1, panels):                                # verticals
        edges.append((bottom[i], top[i], WOOD))
    for i in range(1, panels - 1):                            # diagonals slope toward the middle
        if i + 0.5 < panels / 2:
            edges.append((top[i], bottom[i + 1], WOOD))
        else:
            edges.append((top[i + 1], bottom[i], WOOD))

    return nodes, edges

def make_top_op_truss():

    nodes = []
    edges = []

    step_size = 2
    max_len = 3

    X = np.arange(0, 9, step_size)
    Y = np.arange(-2, 4, step_size)

    nodes = [(x, 0) for x in range(0, 9, 2)]
    edges = [(i, i+1, ROAD) for i in range(4)]

    for x in X:
        for y in Y:
            if y != 0:
                nodes.append((x,y))

    n = len(nodes)
    for i in range(n):
        for j in range(i+1, n):

            x1, y1 = nodes[i]
            x2, y2 = nodes[j]

            if np.sqrt((x2-x1)**2 + (y2-y1)**2) <= max_len:
                edges.append((i, j, WOOD))

    print("Nodes:", len(nodes))
    print("Edges:", len(edges))

    return nodes, edges

if __name__ == "__main__":
    # nodes, edges = make_bridge()
    nodes, edges = make_top_op_truss()

    visualize_bridge(nodes, edges, title="")