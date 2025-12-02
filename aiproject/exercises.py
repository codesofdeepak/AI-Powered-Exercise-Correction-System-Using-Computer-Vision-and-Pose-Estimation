"""
exercises.py
Stable rep counting + feedback tuned for FRONT VIEW camera.
BICEP CURL FIXED with:
- stable top/bottom detection
- deadzone filtering
- non-repeating feedback
"""

import time
from utils import angle_between_points, MovingAverageSmoother

# Pose landmark indices
LEFT_SHOULDER = 11; RIGHT_SHOULDER = 12
LEFT_ELBOW = 13; RIGHT_ELBOW = 14
LEFT_WRIST = 15; RIGHT_WRIST = 16
LEFT_HIP = 23; RIGHT_HIP = 24
LEFT_KNEE = 25; RIGHT_KNEE = 26
LEFT_ANKLE = 27; RIGHT_ANKLE = 28


# -------------------------- BASE CLASS -------------------------
class BaseExercise:
    def __init__(self):
        self.count = 0
        self.stage = None
        self.last_count_time = 0
        self.count_cooldown = 1.0

        self.last_feedback_time = 0
        self.feedback_cooldown = 1.2

        self.smoothers = {}

    def _smooth(self, name, value, window=8):
        if value is None:
            return None
        if name not in self.smoothers:
            self.smoothers[name] = MovingAverageSmoother(window)
        return self.smoothers[name].add(value)

    def can_count(self):
        return time.time() - self.last_count_time > self.count_cooldown

    def mark_count(self):
        self.last_count_time = time.time()

    def stable_feedback(self, fb_list):
        now = time.time()
        if now - self.last_feedback_time < self.feedback_cooldown:
            return ["Hold your form..."]
        self.last_feedback_time = now

        if not fb_list:
            return ["Form OK"]

        good = [f for f in fb_list if "Good" in f or "OK" in f]
        if good:
            return [good[0]]

        return [sorted(fb_list, key=len, reverse=True)[0]]


# ----------------------------- FIXED BICEP CURL -----------------------------
class BicepCurl(BaseExercise):
    """
    Improved Bicep Curl logic with:
    - Deadzone filtering
    - Stable top/bottom detection
    - Only one feedback per position
    - No repeated messages
    - Very smooth rep counting
    """

    def __init__(self):
        super().__init__()
        self.extended = 155       # bottom position
        self.curled = 65          # top position

        self.hys = 12             # hysteresis
        self.deadzone = 8         # ignore tiny changes

        self.last_stable_time = 0
        self.stable_wait = 0.5    # sec before giving correction

        self.last_feedback_type = None  # "top" or "bottom"

    def update(self, lm):
        fb = []
        angs = {}

        try:
            r = angle_between_points(lm[RIGHT_SHOULDER], lm[RIGHT_ELBOW], lm[RIGHT_WRIST])
            l = angle_between_points(lm[LEFT_SHOULDER], lm[LEFT_ELBOW], lm[LEFT_WRIST])
        except:
            return {"count": self.count, "stage": self.stage, "feedback": ["No person detected"], "angles": {}}

        r = self._smooth("rc", r)
        l = self._smooth("lc", l)

        angle = None
        if r and l: angle = (r + l) / 2
        elif r: angle = r
        else: angle = l

        angs["elbow"] = angle

        # ----------------- REP COUNTING -----------------
        if angle > self.extended - self.hys:
            self.stage = "down"

        if self.stage == "down" and angle < self.curled + self.hys:
            if self.can_count():
                self.count += 1
                self.mark_count()
                self.last_feedback_type = None
                fb.append("Good rep!")
            self.stage = "up"

        # ----------------- FEEDBACK CONTROL -----------------
        now = time.time()

        # Ignore tiny angle changes
        if abs(angle - angs["elbow"]) < self.deadzone:
            return {
                "count": self.count,
                "stage": self.stage,
                "feedback": ["Hold your form..."],
                "angles": angs
            }

        # Detect stable top or bottom positions
        is_top = angle < self.curled + self.hys
        is_bottom = angle > self.extended - self.hys

        if is_top or is_bottom:
            if now - self.last_stable_time > self.stable_wait:

                if is_top and self.last_feedback_type != "top":
                    fb.append("Squeeze at the top and keep elbow steady")
                    self.last_feedback_type = "top"

                elif is_bottom and self.last_feedback_type != "bottom":
                    fb.append("Fully extend your arm at the bottom")
                    self.last_feedback_type = "bottom"

            self.last_stable_time = now

        else:
            fb.append("Controlled movement...")

        return {
            "count": self.count,
            "stage": self.stage,
            "feedback": self.stable_feedback(fb),
            "angles": angs
        }


# ----------------------------- SQUAT -----------------------------
class Squat(BaseExercise):
    def __init__(self):
        super().__init__()
        self.down = 100
        self.up = 155
        self.hys = 10

    def update(self, lm):
        fb = []
        angs = {}

        try:
            lk = angle_between_points(lm[LEFT_HIP], lm[LEFT_KNEE], lm[LEFT_ANKLE])
            rk = angle_between_points(lm[RIGHT_HIP], lm[RIGHT_KNEE], lm[RIGHT_ANKLE])
        except:
            return {"count": self.count, "stage": self.stage, "feedback": ["No person detected"], "angles": {}}

        lk = self._smooth("lk", lk)
        rk = self._smooth("rk", rk)
        knee = (lk + rk) / 2
        angs["knee"] = knee

        if knee > self.up - self.hys:
            self.stage = "up"

        if self.stage == "up" and knee < self.down + self.hys:
            if self.can_count():
                self.count += 1
                self.mark_count()
                fb.append("Good squat rep")
            self.stage = "down"

        if knee > 140: fb.append("Go deeper")
        if knee < 80: fb.append("Don’t go too low")

        return {"count": self.count, "stage": self.stage, "feedback": self.stable_feedback(fb), "angles": angs}


# ----------------------------- PUSH-UP -----------------------------
class PushUp(BaseExercise):
    def __init__(self):
        super().__init__()
        self.down = 90
        self.up = 160
        self.hys = 10

    def update(self, lm):
        fb = []
        angs = {}

        try:
            le = angle_between_points(lm[LEFT_SHOULDER], lm[LEFT_ELBOW], lm[LEFT_WRIST])
            re = angle_between_points(lm[RIGHT_SHOULDER], lm[RIGHT_ELBOW], lm[RIGHT_WRIST])
        except:
            return {"count": 0, "stage": self.stage, "feedback": ["No person detected"], "angles": {}}

        le = self._smooth("ple", le)
        re = self._smooth("pre", re)
        elbow = (le + re) / 2
        angs["elbow"] = elbow

        if elbow > self.up - self.hys:
            self.stage = "up"

        if self.stage == "up" and elbow < self.down + self.hys:
            if self.can_count():
                self.count += 1
                self.mark_count()
                fb.append("Good push-up rep")
            self.stage = "down"

        return {"count": self.count,"stage": self.stage,"feedback": self.stable_feedback(fb),"angles": angs}


# ----------------------------- SHOULDER PRESS -----------------------------
class ShoulderPress(BaseExercise):
    def __init__(self):
        super().__init__()
        self.top = 45
        self.bottom = 100
        self.hys = 10

    def update(self, lm):
        fb = []
        angs = {}

        try:
            le = angle_between_points(lm[LEFT_ELBOW], lm[LEFT_SHOULDER], lm[LEFT_HIP])
            re = angle_between_points(lm[RIGHT_ELBOW], lm[RIGHT_SHOULDER], lm[RIGHT_HIP])
        except:
            return {"count": self.count, "stage": self.stage, "feedback": ["No person detected"], "angles": {}}

        le = self._smooth("sle", le)
        re = self._smooth("sre", re)

        elev = (le + re) / 2
        angs["shoulder_elev"] = elev

        if elev > self.bottom - self.hys:
            self.stage = "down"

        if self.stage == "down" and elev < self.top + self.hys:
            if self.can_count():
                self.count += 1
                self.mark_count()
                fb.append("Good shoulder press rep")
            self.stage = "up"

        return {"count": self.count, "stage": self.stage, "feedback": self.stable_feedback(fb), "angles": angs}


# ----------------------------- LUNGE -----------------------------
class Lunge(BaseExercise):
    def __init__(self):
        super().__init__()
        self.down = 95
        self.up = 155
        self.hys = 10

    def update(self, lm):
        fb = []
        angs = {}

        try:
            lk = angle_between_points(lm[LEFT_HIP], lm[LEFT_KNEE], lm[LEFT_ANKLE])
            rk = angle_between_points(lm[RIGHT_HIP], lm[RIGHT_KNEE], lm[RIGHT_ANKLE])
        except:
            return {"count": 0, "stage": self.stage, "feedback": ["No person detected"], "angles": {}}

        lk = self._smooth("ll", lk)
        rk = self._smooth("rr", rk)

        knee = min(lk, rk)
        angs["knee"] = knee

        if knee > self.up - self.hys:
            self.stage = "up"

        if self.stage == "up" and knee < self.down + self.hys:
            if self.can_count():
                self.count += 1
                self.mark_count()
                fb.append("Good lunge rep")
            self.stage = "down"

        return {"count": self.count, "stage": self.stage,"feedback": self.stable_feedback(fb),"angles": angs}
