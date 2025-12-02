"""
utils.py
Utility helpers: landmark conversion, angle calc, smoothing, drawing, FPS.
"""

import math
import numpy as np
import cv2
from collections import deque
import time

def landmarks_to_np(landmarks, image_w, image_h):
    pts = np.zeros((33, 2), dtype=np.float32)
    for i, lm in enumerate(landmarks):
        pts[i, 0] = lm.x * image_w
        pts[i, 1] = lm.y * image_h
    return pts

def angle_between_points(a, b, c):
    a = np.array(a, dtype=float)
    b = np.array(b, dtype=float)
    c = np.array(c, dtype=float)
    ab = a - b
    cb = c - b
    denom = (np.linalg.norm(ab) * np.linalg.norm(cb))
    if denom == 0:
        return None
    cosv = np.dot(ab, cb) / denom
    cosv = float(np.clip(cosv, -1.0, 1.0))
    return float(math.degrees(math.acos(cosv)))

class MovingAverageSmoother:
    def __init__(self, window=8):
        self.window = deque(maxlen=window)

    def add(self, value):
        if value is None:
            return None
        self.window.append(float(value))
        return sum(self.window) / len(self.window)

def draw_text_overlay(frame, text, pos=(10,30), color=(255,255,255), scale=0.7, thickness=2, bgcolor=(0,0,0)):
    x, y = pos
    (w, h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    cv2.rectangle(frame, (x-6, y-6), (x + w + 6, y + h + 6), bgcolor, -1)
    cv2.putText(frame, text, (x, y + h - 6), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)

def draw_landmarks_on_frame(frame, pts, point_color=(0,255,0), line_color=(200,200,200)):
    for (x, y) in pts:
        cv2.circle(frame, (int(x), int(y)), 3, point_color, -1)

    skeleton = [
        (11,13),(13,15),(12,14),(14,16),
        (11,12),(23,24),(23,25),(24,26),
        (25,27),(26,28)
    ]
    for a,b in skeleton:
        p1 = tuple(pts[a].astype(int))
        p2 = tuple(pts[b].astype(int))
        cv2.line(frame, p1, p2, line_color, 1)

class FPSCounter:
    def __init__(self):
        self._t0 = time.time()
        self._frames = 0
        self.fps = 0.0

    def tick(self):
        self._frames += 1
        now = time.time()
        if now - self._t0 >= 1.0:
            self.fps = self._frames / (now - self._t0)
            self._frames = 0
            self._t0 = now
        return self.fps
