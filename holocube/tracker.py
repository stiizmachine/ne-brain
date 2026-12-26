"""Runs on a laptop with a webcam. Finds your eyes and hands and tells the cube.

  pip install mediapipe opencv-python
  python3 tracker.py CUBE_IP_ADDRESS
"""
import json
import math
import socket
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# Measure these. Camera lens position relative to the cube's centre, in mm
# (x right, y up, z toward you). The camera is level and faces you.
CAMERA = (0.0, 150.0, -60.0)
CAMERA_WIDTH_DEGREES = 62.0  # horizontal field of view; typical webcams are 55-75
EYE_SPACING = 63.0           # mm, average adult

BASE = "https://storage.googleapis.com/mediapipe-models/"
MODELS = {
    "face.tflite": BASE + "face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite",
    "hand.task": BASE + "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
}


def model(name):
    path = Path(__file__).with_name(name)
    if not path.exists():
        urllib.request.urlretrieve(MODELS[name], path)
    return str(path)


def make_finders():
    face = vision.FaceDetector.create_from_options(
        vision.FaceDetectorOptions(base_options=BaseOptions(model_asset_path=model("face.tflite"))))
    hands = vision.HandLandmarker.create_from_options(
        vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path=model("hand.task")), num_hands=2))
    return face, hands


def eye_position(left, right, width, height):
    """Where your eyes are, in cube millimetres, from their pixel positions."""
    focal = width / 2 / math.tan(math.radians(CAMERA_WIDTH_DEGREES) / 2)
    gap = math.hypot(left[0] - right[0], left[1] - right[1])
    distance = focal * EYE_SPACING / gap
    u, v = (left[0] + right[0]) / 2, (left[1] + right[1]) / 2
    # the camera faces you, so its picture's right is the cube's left
    return [CAMERA[0] - (u - width / 2) * distance / focal,
            CAMERA[1] - (v - height / 2) * distance / focal,
            CAMERA[2] + distance]


def pinches(hand_list, aspect):
    """Midpoint of each pinching hand, mirrored so your right is positive."""
    found = []
    for hand in hand_list:
        points = [((1 - p.x) * aspect, p.y) for p in hand]
        size = math.dist(points[0], points[9]) or 1
        fist = all(math.dist(points[t], points[0]) < size * 1.15 for t in (8, 12, 16, 20))
        if not fist and math.dist(points[4], points[8]) < size * 0.4:
            found.append(((points[4][0] + points[8][0]) / 2, (points[4][1] + points[8][1]) / 2))
    return sorted(found)


class Gestures:
    def __init__(self):
        self.last = []

    def step(self, now):
        turn, zoom = (0.0, 0.0), 1.0
        if len(now) == 1 and len(self.last) == 1:
            turn = ((now[0][0] - self.last[0][0]) * 5, (now[0][1] - self.last[0][1]) * 5)
        elif len(now) == 2 and len(self.last) == 2:
            zoom = math.dist(*now) / (math.dist(*self.last) or 1)
        self.last = now
        return turn, zoom


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    link = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    face, hands = make_finders()
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        sys.exit("No camera found.")
    gestures, eye = Gestures(), None
    print("Tracking. Press Ctrl+C to stop.")
    while True:
        ok, frame = camera.read()
        if not ok:
            time.sleep(0.05)
            continue
        height, width = frame.shape[:2]
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        faces = face.detect(image).detections
        if faces:
            a, b = faces[0].keypoints[:2]
            seen = eye_position((a.x * width, a.y * height), (b.x * width, b.y * height), width, height)
            eye = seen if eye is None else [old + 0.5 * (new - old) for old, new in zip(eye, seen)]
        turn, zoom = gestures.step(pinches(hands.detect(image).hand_landmarks, width / height))
        if eye:
            link.sendto(json.dumps({"eye": eye, "turn": turn, "zoom": zoom}).encode(), (sys.argv[1], 5005))


if __name__ == "__main__":
    main()
