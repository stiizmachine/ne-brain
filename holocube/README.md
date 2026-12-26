# Holocube

Six LED panels form a cube. A camera finds your eyes, and each panel draws the
object from your point of view, so it appears to hang inside the cube. A motion
sensor keeps it still in the room while you tilt the cube.

**Limits:** it looks right to one viewer at a time. The depth comes from the
picture changing as you move, not from each eye seeing a different image. It is
64x64 per face, and it plugs into the wall.

Try it with no hardware: `python3 preview.py`, then open `preview.gif`.

## Parts

| Qty | Part | Notes |
|---|---|---|
| 6 | 64x64 RGB LED panel, 2.5 mm pitch, 160x160 mm, HUB75 | Same model and seller for all six |
| 1 | Raspberry Pi 4 with SD card and its own USB-C supply | Not a Pi 5: these settings are for the Pi 4 |
| 1 | Adafruit RGB Matrix HAT | Needs a little soldering |
| 1 | BNO085 motion sensor board | |
| 1 | [5 V 10 A power supply](https://www.electromaker.io/shop/product/5v-10a-switching-power-supply) (Adafruit 658), sealed | No open-frame supplies with bare mains terminals |
| 1 | 6-way blade fuse block with negative bus, 3 A fuses, thick wire | One fused power lead per panel |
| 5 + 1 | HUB75 ribbon cables | Usually come with the panels |
| 1 | Webcam and a laptop | For eye and hand tracking |
| 1 | `frame.scad`, 3D printed | 196 mm cube, 220 mm bed, supports |

Rough total: US$300–550. Panels are most of it, about US$26–60 each.

## Wiring

**Unplug everything before touching wires.** Check polarity twice: reversed
5 V destroys a panel.

1. On the HAT, bridge the `E` solder jumper. Adafruit panels use pin 8. For
   other sellers, check the panel's datasheet (8 or 16).
2. HAT output to panel 1 `IN`, panel 1 `OUT` to panel 2 `IN`, and so on, in the
   order front, right, back, left, top, bottom.
3. Cut the round plug off the 10 A supply's low-voltage cable, check which
   wire is + with a multimeter, and connect it to the fuse block. Run power from
   the block to **each** panel. Do not feed the panels through the HAT.
4. Sensor to HAT: `VIN`→3V, `GND`→GND, `SDA`→SDA, `SCL`→SCL. Fix it firmly,
   flat, with its X arrow to the right and Y arrow toward the back.

## Assembly

1. Measure a panel. If it is not 160 x 160 x 15 mm, edit `frame.scad`, and
   `HALF` and `WINDOW` in `cube.py`.
2. Print the frame.
3. Mount the Pi and sensor on the back of the bottom panel, raised on foam tape
   so nothing metal touches it.
4. Stick the other five panels onto their ledges with foam tape.
5. Connect every cable, then fit the bottom panel last. Take the cables out
   through one of its edges (notch the ledge if needed). Leave it untaped until
   everything works.

A full-white cube could draw 24 A. `run.py` caps brightness at 40% (just under
10 A), and line drawings use far less. Don't raise the cap without a bigger
supply and more airflow.

## Software on the Pi

In `/boot/firmware/config.txt`:

    dtparam=i2c_arm=on
    dtparam=i2c_arm_baudrate=400000
    dtparam=audio=off

Reboot, then:

    sudo apt update && sudo apt install -y git python3-dev cython3 python3-venv
    python3 -m venv ~/cubeenv
    ~/cubeenv/bin/pip install numpy pillow adafruit-circuitpython-bno08x
    git clone https://github.com/hzeller/rpi-rgb-led-matrix
    ~/cubeenv/bin/pip install ./rpi-rgb-led-matrix

Copy this folder to the Pi, then:

    sudo ~/cubeenv/bin/python run.py --test

Each face should show its own name, arrow up. Fix mistakes with `ORDER` and
`SPIN` at the top of `run.py`. Then run it without `--test`.

## Tracking, on the laptop

Put the webcam on a stand just behind and above the cube, level, facing you.
Measure its position from the cube's centre and set `CAMERA` in `tracker.py`.

    pip install mediapipe opencv-python
    python3 tracker.py THE_PI_IP_ADDRESS

Use a home network you trust: the cube accepts tracking packets from any device
on it (UDP port 5005).

## Using it

- Move your head to look around the object.
- Turn or tilt the cube to see its other sides.
- Pinch and move to spin the object. Pinch with both hands to resize it.
- Give the cube a shake for the next object.

If the object swims the wrong way when you tilt the cube, the sensor is not
mounted as described: edit `SENSOR_TO_CUBE` in `run.py`.

## Tested so far

The projection math, packet handling, frame model, and face and hand detection
on still photos. **Not tested on real panels, sensor or live camera**, since no
hardware exists yet. Expect to adjust the settings at the tops of `run.py` and
`tracker.py`.
