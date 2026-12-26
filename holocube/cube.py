"""Geometry and drawing for the six-panel cube. No hardware needed.

Cube frame, in millimetres, origin at the centre: x right, y up, z toward you.
An object is drawn on a panel where the line from your eye to it crosses that
panel, so it appears to hang inside the cube.
"""
import numpy as np
from PIL import Image, ImageDraw

HALF = 98.0    # centre to panel face (196 mm frame)
WINDOW = 80.0  # half of one 160 mm panel
PIXELS = 64

# name: (outward normal, panel's right, panel's up), as seen from outside
FACES = {
    "front":  ((0, 0, 1),  (1, 0, 0),  (0, 1, 0)),
    "right":  ((1, 0, 0),  (0, 0, -1), (0, 1, 0)),
    "back":   ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    "left":   ((-1, 0, 0), (0, 0, 1),  (0, 1, 0)),
    "top":    ((0, 1, 0),  (1, 0, 0),  (0, 0, -1)),
    "bottom": ((0, -1, 0), (1, 0, 0),  (0, 0, 1)),
}


def project(points, eye, face):
    """Pixel position on `face` of each 3D point as seen from `eye`.
    Returns None when the eye is behind that face."""
    n, u, v = (np.array(a, float) for a in FACES[face])
    eye = np.asarray(eye, float)
    height = eye @ n - HALF
    if height <= 1:
        return None
    rays = np.asarray(points, float) - eye
    t = -height / (rays @ n)
    hit = eye + rays * t[..., None] - HALF * n
    x = (hit @ u / WINDOW + 1) / 2 * PIXELS
    y = (1 - hit @ v / WINDOW) / 2 * PIXELS
    return np.stack([x, y], axis=-1)


def render(segments, eye, color=(60, 220, 255)):
    """One 64x64 picture per face. `segments` has shape (n, 2, 3)."""
    images = {}
    for face in FACES:
        image = Image.new("RGB", (PIXELS, PIXELS))
        flat = project(segments, eye, face)
        if flat is not None:
            draw = ImageDraw.Draw(image)
            # far lines first and dimmer, to strengthen the depth cue
            depth = np.asarray(segments).mean(axis=1) @ np.array(eye, float) / np.linalg.norm(eye)
            for i in np.argsort(depth):
                k = float(np.clip(0.65 + depth[i] / 140, 0.25, 1))
                draw.line([tuple(flat[i, 0]), tuple(flat[i, 1])], fill=tuple(int(c * k) for c in color))
        images[face] = image
    return images


def _path(points):
    return [(points[i - 1], points[i]) for i in range(1, len(points))]


def globe(r=62):
    segments = []
    turn = np.linspace(0, 2 * np.pi, 33)
    for lat in np.radians([-60, -30, 0, 30, 60]):
        segments += _path([(r * np.cos(lat) * np.sin(a), r * np.sin(lat), r * np.cos(lat) * np.cos(a)) for a in turn])
    half = np.linspace(-np.pi / 2, np.pi / 2, 17)
    for lon in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        segments += _path([(r * np.cos(a) * np.sin(lon), r * np.sin(a), r * np.cos(a) * np.cos(lon)) for a in half])
    return np.array(segments)


def box(r=42):
    corners = np.array([(x, y, z) for x in (-r, r) for y in (-r, r) for z in (-r, r)], float)
    return np.array([(a, b) for i, a in enumerate(corners) for b in corners[i + 1:] if np.sum(a != b) == 1])


def helix(r=30):
    segments = []
    t = np.linspace(0, 1, 49)
    strands = [[(r * np.cos(6 * np.pi * s + o), s * 130 - 65, r * np.sin(6 * np.pi * s + o)) for s in t] for o in (0, np.pi)]
    for strand in strands:
        segments += _path(strand)
    segments += [(strands[0][i], strands[1][i]) for i in range(0, 49, 4)]
    return np.array(segments)


MODELS = [globe(), box(), helix()]


def quat_matrix(i, j, k, real):
    q = np.array([i, j, k, real], float)
    i, j, k, real = q / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (j * j + k * k), 2 * (i * j - k * real), 2 * (i * k + j * real)],
        [2 * (i * j + k * real), 1 - 2 * (i * i + k * k), 2 * (j * k - i * real)],
        [2 * (i * k - j * real), 2 * (j * k + i * real), 1 - 2 * (i * i + j * j)],
    ])


def into_cube(segments, eye, tilt):
    """`tilt` is the cube's rotation away from its starting pose. Moving both the
    object and the eye by its inverse keeps the object still in the room."""
    # for row vectors, x @ tilt is the inverse rotation
    return segments @ tilt, np.asarray(eye, float) @ tilt
