import math
from collections import deque

TIPS, PIPS = [8, 12, 16, 20], [6, 10, 14, 18]
REPEATABLE = {"thumbs_up", "thumbs_down", "point_right", "point_left"}
POINTS = ("point_right", "point_left")


def _d(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


ML_MAP = {"Open_Palm": "palm", "Closed_Fist": "fist", "Pointing_Up": "point", "Victory": "peace",
          "Thumb_Up": "thumbs_up", "Thumb_Down": "thumbs_down"}


def classify(lm, ml=None):
    w = lm[0]
    palm = _d(lm[0], lm[9]) or 1e-6
    f = [_d(lm[t], w) > _d(lm[p], w) * 1.05 for t, p in zip(TIPS, PIPS)]
    thumb = _d(lm[4], lm[5]) > palm * 0.45 and _d(lm[4], lm[17]) > _d(lm[2], lm[17]) * 1.05
    if _d(lm[4], lm[8]) < palm * 0.26 and _d(lm[8], w) > palm * 0.95:
        return "pinch"
    if ml and ml[1] >= 0.6 and ml[0] in ML_MAP:
        return ML_MAP[ml[0]]
    if all(f) and thumb:
        return "palm"
    if not any(f):
        if thumb:
            dy = (lm[2].y - lm[4].y) / palm
            if dy > 0.45:
                return "thumbs_up"
            if dy < -0.45:
                return "thumbs_down"
        return "fist"
    if f == [True, False, False, False]:
        dx, dy = lm[8].x - lm[5].x, lm[8].y - lm[5].y
        if abs(dx) > abs(dy) * 1.3:
            return "point_right" if dx > 0 else "point_left"
        if dy < 0 and abs(dy) > abs(dx) * 1.7:
            return "point"
        return None
    if f == [True, True, False, False]:
        return "peace"
    return None


class HandTracker:
    def __init__(self, cfg):
        self.hold = cfg.get("hold_time", 0.6)
        self.cool = cfg.get("cooldown", 0.9)
        self.sw_dist = cfg.get("swipe_distance", 0.15)
        self.sw_time = cfg.get("swipe_time", 0.5)
        self.p_hold = cfg.get("point_hold", 0.3)
        self.p_rep = cfg.get("point_repeat", 0.8)
        self.hist = deque()
        self.labels = deque(maxlen=5)
        self.cur, self.since, self.fired, self.last_rep = None, 0, False, 0
        self.block_until = 0
        self.locked = False
        self.fist_lock = cfg.get("fist_lock", False)
        self.progress = 0.0

    def reset(self):
        self.progress = 0.0
        self.hist.clear()
        self.labels.clear()
        self.cur, self.fired = None, False

    def update(self, lm, t, ml=None):
        self.labels.append(classify(lm, ml))
        g = max(set(self.labels), key=self.labels.count)
        x, y = lm[0].x, lm[9].y
        self.hist.append((t, x, y))
        while self.hist and t - self.hist[0][0] > 1.2:
            self.hist.popleft()
        if t < self.block_until:
            return g, None

        if not self.locked and g in ("palm", None):
            past = [h for h in self.hist if t - h[0] <= self.sw_time]
            if len(past) >= 3:
                dx, dy = x - past[0][1], y - past[0][2]
                if abs(dx) > self.sw_dist and abs(dy) < abs(dx) * 0.6:
                    self.block_until = t + self.cool
                    self.hist.clear()
                    self.cur, self.fired = None, True
                    return g, "swipe_right" if dx > 0 else "swipe_left"

        if g != self.cur:
            self.cur, self.since, self.fired = g, t, False
            return g, None
        if g is None:
            return g, None

        need = 1.5 if g == "fist" else 0.2 if g == "pinch" else self.p_hold if g in POINTS else self.hold
        win = [h for h in self.hist if h[0] >= self.since]
        tol = 0.12 if g in POINTS else 0.06
        still = max(h[1] for h in win) - min(h[1] for h in win) < tol if win else False
        self.progress = 0.0 if self.fired or not still else min(1.0, (t - self.since) / need)
        if t - self.since >= need and still:
            if not self.fired:
                self.fired, self.last_rep = True, t
                if g == "fist":
                    if not self.fist_lock:
                        return g, None
                    self.locked = not self.locked
                    return g, "lock" if self.locked else "unlock"
                return g, None if self.locked else g
            rep = self.p_rep if g in POINTS else 0.45
            if g in REPEATABLE and not self.locked and t - self.last_rep > rep:
                self.last_rep = t
                return g, g
        return g, None


class _Hold:
    def __init__(self, hold, repeat=None):
        self.hold, self.repeat = hold, repeat
        self.since, self.last = None, 0

    def update(self, active, t):
        if not active:
            self.since = None
            return False
        if self.since is None:
            self.since, self.last = t, 0
            return False
        if t - self.since < self.hold:
            return False
        if not self.last or (self.repeat and t - self.last >= self.repeat):
            self.last = t
            return True
        return False


class FaceTracker:
    """حركات الراس والشفايف والعين، مقارنة بوضعك الطبيعي (بيتعلمه لوحده)."""

    def __init__(self, cfg):
        self.yaw_thr = cfg.get("yaw_threshold", 0.22)
        self.roll_thr = cfg.get("roll_threshold", 14)
        self.nod_thr = cfg.get("nod_threshold", 0.07)
        self.mthr = cfg.get("mouth_threshold", 0.16)
        self.smile_thr = cfg.get("smile_threshold", 0.55)
        hold = cfg.get("hold_time", 0.45)
        self.h = {
            "head_right": _Hold(hold, cfg.get("head_repeat", 1.0)),
            "head_left": _Hold(hold, cfg.get("head_repeat", 1.0)),
            "tilt_right": _Hold(0.4, 0.45),
            "tilt_left": _Hold(0.4, 0.45),
            "mouth_open": _Hold(cfg.get("mouth_hold", 0.8)),
            "smile": _Hold(cfg.get("smile_hold", 0.7)),
            "kiss": _Hold(cfg.get("kiss_hold", 0.7)),
            "eyes_closed": _Hold(cfg.get("eyes_hold", 1.2)),
        }
        self.base = None
        self.bsb = None
        self.enabled = cfg.get("expressions", {}) or {}
        self.nod_start = None
        self.info = {}

    def update(self, lm, t, bs=None):
        bs = bs or {}
        face_h = _d(lm[10], lm[152]) or 1e-6
        face_w = _d(lm[234], lm[454]) or 1e-6
        l, r, nose = lm[234], lm[454], lm[1]
        yaw = (nose.x - (l.x + r.x) / 2) / ((r.x - l.x) or 1e-6)
        e1, e2 = sorted((lm[33], lm[263]), key=lambda p: p.x)
        roll = math.degrees(math.atan2(e2.y - e1.y, e2.x - e1.x))
        eye_y = (lm[33].y + lm[263].y) / 2
        pitch = (nose.y - eye_y) / ((lm[152].y - eye_y) or 1e-6)
        mouth = _d(lm[13], lm[14]) / face_h
        width = _d(lm[61], lm[291]) / face_w
        ear = (_d(lm[159], lm[145]) / (_d(lm[33], lm[133]) or 1e-6)
               + _d(lm[386], lm[374]) / (_d(lm[362], lm[263]) or 1e-6)) / 2

        if self.base is None:
            self.base = {"pitch": pitch, "width": width, "ear": ear}
        b = self.base
        neutral = abs(yaw) < self.yaw_thr / 2 and abs(roll) < self.roll_thr / 2 and mouth < self.mthr / 2
        if neutral:
            for k, v in (("pitch", pitch), ("width", width), ("ear", ear)):
                if k != "pitch" or abs(v - b[k]) < self.nod_thr:
                    b[k] += (v - b[k]) * 0.03

        closed = mouth < self.mthr / 3
        raw = {"smile": (bs.get("mouthSmileLeft", 0) + bs.get("mouthSmileRight", 0)) / 2,
               "blink": (bs.get("eyeBlinkLeft", 0) + bs.get("eyeBlinkRight", 0)) / 2,
               "jaw": bs.get("jawOpen", 0), "pucker": bs.get("mouthPucker", 0)}
        if self.bsb is None:
            self.bsb = dict(raw)
        # الفرق عن وشك الطبيعي (بيتعلمه ببطء، ومش بيتعلم وانت عامل تعبير)
        rel = {k: v - self.bsb[k] for k, v in raw.items()}
        for k, v in raw.items():
            if rel[k] < 0.15:
                self.bsb[k] += (v - self.bsb[k]) * 0.02
        smile, blink = rel["smile"], rel["blink"]
        states = {
            "head_right": yaw > self.yaw_thr,
            "head_left": yaw < -self.yaw_thr,
            "tilt_right": roll > self.roll_thr and abs(yaw) < self.yaw_thr,
            "tilt_left": roll < -self.roll_thr and abs(yaw) < self.yaw_thr,
            "mouth_open": rel["jaw"] > 0.45 if bs else mouth > self.mthr,
            "smile": smile > self.smile_thr if bs else (width > b["width"] * 1.15 and mouth < self.mthr),
            "kiss": rel["pucker"] > 0.5 and raw["smile"] < 0.15 and raw["jaw"] < 0.2 if bs
            else (width < b["width"] * 0.8 and closed),
            "eyes_closed": blink > 0.5 if bs else ear < b["ear"] * 0.5,
        }
        states = {k: v and self.enabled.get(k, True) for k, v in states.items()}
        events = [k for k, st in states.items() if self.h[k].update(st, t)]

        dp = pitch - b["pitch"]
        if not self.enabled.get("nod", True):
            pass
        elif self.nod_start is None and dp > self.nod_thr and abs(yaw) < self.yaw_thr:
            self.nod_start = t
        elif self.nod_start is not None:
            if t - self.nod_start > 0.9:
                self.nod_start = None
            elif dp < self.nod_thr / 3:
                self.nod_start = None
                events.append("nod")

        active = [k for k, st in states.items() if st]
        self.info = {"yaw": yaw, "roll": roll, "pitch": dp, "active": active, "smile": max(smile, 0)}
        return events
