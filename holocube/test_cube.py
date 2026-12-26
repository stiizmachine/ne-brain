"""python3 -m unittest test_cube"""
import unittest

import numpy as np

import cube
import run


class CubeTest(unittest.TestCase):
    def test_pixels_lie_on_the_line_of_sight(self):
        eye = np.array([260.0, 240.0, 400.0])
        point = np.array([20.0, -30.0, 10.0])
        for name in ("front", "right", "top"):
            x, y = cube.project(point, eye, name)
            n, u, v = (np.array(a, float) for a in cube.FACES[name])
            on_panel = (n * cube.HALF + u * (x / 64 * 2 - 1) * cube.WINDOW
                        + v * (1 - y / 64 * 2) * cube.WINDOW)
            off_line = np.cross(on_panel - eye, point - eye)
            self.assertLess(np.linalg.norm(off_line) / np.linalg.norm(point - eye), 1e-6)

    def test_faces_turned_away_stay_dark(self):
        images = cube.render(cube.globe(), (0, 0, 500))
        self.assertIsNotNone(images["front"].getbbox())
        for name in ("back", "left", "right", "top", "bottom"):
            self.assertIsNone(images[name].getbbox(), name)

    def test_panel_axes_are_right_handed(self):
        for n, u, v in cube.FACES.values():
            self.assertTrue(np.array_equal(np.cross(u, v), n))

    def test_tilting_the_cube_leaves_the_object_still_in_the_room(self):
        tilt = cube.quat_matrix(0, np.sin(0.4), 0, np.cos(0.4))
        shape, eye = cube.into_cube(cube.box(), (10, 200, 400), tilt)
        np.testing.assert_allclose(shape @ tilt.T, cube.box(), atol=1e-9)
        np.testing.assert_allclose(tilt @ eye, (10, 200, 400), atol=1e-9)

    def test_bad_packets_are_ignored(self):
        state = {"eye": np.zeros(3), "turn": np.eye(3), "zoom": 1.0}
        for data in (b"junk", b"[1]", b"{}", b'{"eye":[1,2]}', b'{"eye":[1,2,NaN]}', b'{"eye":5}'):
            run.read_message(data, state)
        np.testing.assert_array_equal(state["eye"], np.zeros(3))
        run.read_message(b'{"eye":[1,2,3],"zoom":9}', state)
        np.testing.assert_array_equal(state["eye"], [1, 2, 3])
        self.assertEqual(state["zoom"], 1.3)

    def test_strip_is_one_wide_picture(self):
        self.assertEqual(run.strip(run.test_images()).size, (384, 64))


if __name__ == "__main__":
    unittest.main()
