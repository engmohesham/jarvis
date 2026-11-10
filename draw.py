import time

import cv2

BLUE = (255, 140, 20)     # BGR
PURPLE = (220, 40, 170)
DEEP = (200, 30, 110)


def grad(s, a=BLUE, b=PURPLE):
    s = abs((s % 2.0) - 1.0)
    return tuple(int(a[i] + (b[i] - a[i]) * s) for i in range(3))


def connections(frame, lm, conns, thickness=1, dim=1.0, speed=0.35, alpha=1.0):
    if alpha < 1.0:
        layer = frame.copy()
        pts = connections(layer, lm, conns, thickness, dim, speed)
        cv2.addWeighted(layer, alpha, frame, 1 - alpha, 0, frame)
        return pts
    h, w = frame.shape[:2]
    t = time.time() * speed
    pts = [(int(p.x * w), int(p.y * h)) for p in lm]
    for a, b in conns:
        if a >= len(pts) or b >= len(pts):
            continue
        p1, p2 = pts[a], pts[b]
        c = grad(p1[1] / h * 1.4 + p1[0] / w * 0.6 + t)
        if dim != 1.0:
            c = tuple(int(v * dim) for v in c)
        cv2.line(frame, p1, p2, c, thickness, cv2.LINE_AA)
    return pts


def hand(frame, lm, conns, alpha=0.7):
    layer = frame.copy()
    _hand(layer, lm, conns)
    cv2.addWeighted(layer, alpha, frame, 1 - alpha, 0, frame)


def _hand(frame, lm, conns):
    pts = connections(frame, lm, conns, thickness=2)
    h = frame.shape[0]
    t = time.time() * 0.35
    for x, y in pts:
        cv2.circle(frame, (x, y), 3, grad(y / h * 1.4 + t + 0.5), -1, cv2.LINE_AA)


import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except Exception:
    arabic_reshaper = None

FONT_PATHS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "Cairo-SemiBold.ttf"),
              os.path.expanduser("~/.local/share/fonts/cairo/static/Cairo-SemiBold.ttf"),
              "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/System/Library/Fonts/GeezaPro.ttc"]
_fonts = {}


def _font(px):
    if px not in _fonts:
        path = next((p for p in FONT_PATHS if os.path.exists(p)), None)
        _fonts[px] = ImageFont.truetype(path, px) if path else ImageFont.load_default()
    return _fonts[px]


from PIL import features as _pf

RAQM = _pf.check("raqm")


def _shape(s):
    if RAQM:
        return s
    if arabic_reshaper and re.search(r"[\u0600-\u06FF]", s):
        return get_display(arabic_reshaper.reshape(s))
    return s


def text_size(s, scale=0.6):
    l, t, r, b = _font(int(scale * 30)).getbbox(_shape(s), anchor="ls")
    return r - l, b - t


def text(frame, s, org, scale=0.6, phase=0.0, color=None, stroke=2):
    """كلام بخط Cairo (عربي وإنجليزي). org = (x, baseline y) زي cv2.putText."""
    c = color or grad(time.time() * 0.35 + phase)
    f = _font(int(scale * 30))
    s = _shape(s)
    ox, oy = int(org[0]), int(org[1])
    l, t, r, b = f.getbbox(s, anchor="ls", stroke_width=stroke)
    H, W = frame.shape[:2]
    x0, y0, x1, y1 = max(ox + l - 1, 0), max(oy + t - 1, 0), min(ox + r + 1, W), min(oy + b + 1, H)
    if x1 <= x0 or y1 <= y0:
        return
    roi = Image.fromarray(np.ascontiguousarray(frame[y0:y1, x0:x1][:, :, ::-1]))
    ImageDraw.Draw(roi).text((ox - x0, oy - y0), s, font=f, anchor="ls", fill=(c[2], c[1], c[0]),
                             stroke_width=stroke, stroke_fill=(30, 0, 20))
    frame[y0:y1, x0:x1] = np.asarray(roi)[:, :, ::-1]


def badge(frame, s, center, good=True):
    tw, _ = text_size(s, 0.55)
    th = 16
    x, y = int(center[0] - tw / 2), int(center[1])
    x = max(10, min(x, frame.shape[1] - tw - 14))
    y = max(th + 8, y)
    x1, y1, x2, y2 = x - 8, y - th - 7, x + tw + 8, y + 7
    layer = frame.copy()
    cv2.rectangle(layer, (x1, y1), (x2, y2), PURPLE if good else (60, 30, 50), -1)
    cv2.addWeighted(layer, 0.75, frame, 0.25, 0, frame)
    cv2.rectangle(frame, (x1, y1), (x2, y2), BLUE if good else DEEP, 1, cv2.LINE_AA)
    text(frame, s, (x, y - 1), 0.55, color=(255, 255, 255), stroke=0)


def ring(frame, center, frac, label=""):
    if frac <= 0:
        return
    r = 34
    cv2.circle(frame, center, r, (60, 40, 60), 3, cv2.LINE_AA)
    cv2.ellipse(frame, center, (r, r), -90, 0, 360 * frac, grad(frac), 4, cv2.LINE_AA)
    if label:
        text(frame, label, (center[0] - 30, center[1] + r + 22), 0.5)
