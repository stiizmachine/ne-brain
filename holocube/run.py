"""Runs on the Raspberry Pi inside the cube.

  sudo python3 run.py --test     show each face's name, to set ORDER and SPIN
  sudo python3 run.py            normal operation
"""
import json
import math
import socket
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import cube

ORDER = ["front", "right", "back", "left", "top", "bottom"]  # order along the ribbon cable
SPIN = {face: 0 for face in ORDER}  # degrees to turn a panel's picture: 0, 90, 180, 270
# Sensor axes to cube axes. Default: sensor flat, its X to your right, its Y toward the back.
SENSOR_TO_CUBE = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
PORT = 5005


def open_panels():
    from rgbmatrix import RGBMatrix, RGBMatrixOptions
    options = RGBMatrixOptions()
    options.rows = options.cols = cube.PIXELS
    options.chain_length = 6
    options.hardware_mapping = "adafruit-hat"
    options.gpio_slowdown = 4
    options.pwm_bits = 7
    options.brightness = 40  # percent; caps the current draw
    options.drop_privileges = False  # keep access to the sensor
    return RGBMatrix(options=options)


def open_sensor():
    import board
    import busio
    import adafruit_bno08x
    from adafruit_bno08x.i2c import BNO08X_I2C
    sensor = BNO08X_I2C(busio.I2C(board.SCL, board.SDA, frequency=400000))
    sensor.enable_feature(adafruit_bno08x.BNO_REPORT_GAME_ROTATION_VECTOR)
    sensor.enable_feature(adafruit_bno08x.BNO_REPORT_LINEAR_ACCELERATION)
    return sensor


def rot_x(a):
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def rot_y(a):
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def read_message(data, state):
    """Apply one packet from tracker.py, ignoring anything malformed."""
    try:
        message = json.loads(data)
        eye = [float(x) for x in message["eye"]]
        dx, dy = (float(x) for x in message.get("turn", (0, 0)))
        zoom = float(message.get("zoom", 1))
        if len(eye) != 3 or not all(map(math.isfinite, eye + [dx, dy, zoom])):
            return
    except (ValueError, KeyError, TypeError, AttributeError):
        return
    state["eye"] = np.array(eye)
    state["turn"] = rot_x(dy) @ rot_y(dx) @ state["turn"]
    state["zoom"] = min(1.3, max(0.4, state["zoom"] * zoom))


def strip(images):
    """Join the six pictures in cable order into one 384x64 image."""
    out = Image.new("RGB", (cube.PIXELS * 6, cube.PIXELS))
    for i, face in enumerate(ORDER):
        out.paste(images[face].rotate(-SPIN[face]), (i * cube.PIXELS, 0))
    return out


def test_images():
    images = {}
    for face in ORDER:
        images[face] = Image.new("RGB", (cube.PIXELS, cube.PIXELS))
        draw = ImageDraw.Draw(images[face])
        draw.text((14, 34), face, fill=(255, 255, 255))
        draw.polygon([(32, 6), (22, 22), (42, 22)], fill=(255, 40, 40))  # points to the panel's top
    return images


def main():
    panels = open_panels()
    canvas = panels.CreateFrameCanvas()
    if "--test" in sys.argv:
        panels.SetImage(strip(test_images()))
        input("Each face should show its own name with the arrow up. Enter to quit.")
        return

    sensor = open_sensor()
    link = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    link.bind(("0.0.0.0", PORT))
    link.setblocking(False)

    state = {"eye": np.array([0.0, 250.0, 450.0]), "turn": np.eye(3), "zoom": 1.0}
    start = previous = None
    tilt = np.eye(3)
    model, shaken_at = 0, 0.0
    print("Set the cube in its home position and leave it still for two seconds.")
    time.sleep(2)

    while True:
        try:
            while True:
                read_message(link.recv(1024), state)
        except BlockingIOError:
            pass
        try:
            now_pose = cube.quat_matrix(*sensor.game_quaternion)
            shake = math.hypot(*sensor.linear_acceleration)
        except (OSError, RuntimeError, KeyError, ValueError, TypeError):
            now_pose, shake = previous, 0.0  # a dropped sensor read: keep the last one
        if now_pose is not None:
            previous = now_pose
            if start is None:
                start = now_pose
            tilt = SENSOR_TO_CUBE @ start.T @ now_pose @ SENSOR_TO_CUBE.T
        if shake > 12 and time.time() - shaken_at > 1:  # m/s^2
            model, shaken_at = (model + 1) % len(cube.MODELS), time.time()

        shape = cube.MODELS[model] * state["zoom"] @ state["turn"].T
        shape, eye = cube.into_cube(shape, state["eye"], tilt)
        canvas.SetImage(strip(cube.render(shape, eye)))
        canvas = panels.SwapOnVSync(canvas)


if __name__ == "__main__":
    main()
