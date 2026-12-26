"""See what the finished cube would look like, before buying anything.

  python3 preview.py        writes preview.gif and preview.png
"""
import numpy as np
from PIL import Image, ImageDraw

import cube

SIZE = 480


def view(eye):
    """A photo of the cube taken from `eye`, with its LEDs lit."""
    eye = np.array(eye, float)
    forward = -eye / np.linalg.norm(eye)
    right = np.cross(forward, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)

    def camera(p):
        d = np.asarray(p, float) - eye
        scale = SIZE * 1.7 / (d @ forward)
        return (SIZE / 2 + d @ right * scale, SIZE / 2 - d @ up * scale)

    photo = Image.new("RGB", (SIZE, SIZE), (8, 9, 11))
    draw = ImageDraw.Draw(photo)
    images = cube.render(cube.globe(), eye)
    for face, (n, u, v) in cube.FACES.items():
        n, u, v = (np.array(a, float) for a in (n, u, v))
        if eye @ n <= cube.HALF:
            continue
        def at(x, y, half):
            return camera(n * cube.HALF + u * x * half + v * y * half)
        corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        draw.polygon([at(x, y, cube.HALF) for x, y in corners], fill=(34, 36, 40))  # frame
        draw.polygon([at(x, y, cube.WINDOW) for x, y in corners], fill=(0, 0, 0))   # panel
        pixels = images[face].load()
        step = 2 * cube.WINDOW / cube.PIXELS
        for row in range(cube.PIXELS):
            for col in range(cube.PIXELS):
                if pixels[col, row] != (0, 0, 0):
                    p = n * cube.HALF + u * (-cube.WINDOW + (col + 0.5) * step) + v * (cube.WINDOW - (row + 0.5) * step)
                    x, y = camera(p)
                    draw.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=pixels[col, row])
    return photo


def eye_at(angle, lift=28, distance=520):
    a, b = np.radians(angle), np.radians(lift)
    return distance * np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])


if __name__ == "__main__":
    frames = [view(eye_at(35 + 30 * np.sin(t))) for t in np.linspace(0, 2 * np.pi, 36, endpoint=False)]
    frames[0].save("preview.gif", save_all=True, append_images=frames[1:], duration=80, loop=0)
    view(eye_at(35)).save("preview.png")
