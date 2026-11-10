import os

import cv2
import numpy as np


def _pt(lm, i, w, h):
    return lm[i].x * w, lm[i].y * h


def _row(lm, w, h):
    xs = np.array([p.x for p in lm]) * w
    ys = np.array([p.y for p in lm]) * h
    e1 = np.mean([_pt(lm, 33, w, h), _pt(lm, 133, w, h)], axis=0)
    e2 = np.mean([_pt(lm, 362, w, h), _pt(lm, 263, w, h)], axis=0)
    eyes = sorted([e1, e2], key=lambda p: p[0])
    mouth = sorted([_pt(lm, 61, w, h), _pt(lm, 291, w, h)], key=lambda p: p[0])
    nose = _pt(lm, 1, w, h)
    x0, y0 = xs.min(), ys.min()
    vals = [x0, y0, xs.max() - x0, ys.max() - y0, *eyes[0], *eyes[1], *nose, *mouth[0], *mouth[1], 1.0]
    return np.array(vals, dtype=np.float32).reshape(1, 15)


class FaceID:
    def __init__(self, models_dir, threshold=0.40):
        self.model = os.path.join(models_dir, "face_recognition_sface_2021dec.onnx")
        self.owner_path = os.path.join(models_dir, "owner.npy")
        self.thr = threshold
        self.rec = cv2.FaceRecognizerSF.create(self.model, "") if os.path.exists(self.model) else None
        self.owner = np.load(self.owner_path) if os.path.exists(self.owner_path) else None

    @property
    def ready(self):
        return self.rec is not None and self.owner is not None

    def embed(self, frame, lm):
        h, w = frame.shape[:2]
        aligned = self.rec.alignCrop(frame, _row(lm, w, h))
        f = self.rec.feature(aligned).flatten()
        return f / (np.linalg.norm(f) or 1)

    def score(self, frame, lm):
        if not self.ready:
            return None
        return float(np.max(self.owner @ self.embed(frame, lm)))

    def is_owner(self, frame, lm):
        s = self.score(frame, lm)
        return s is None or s >= self.thr, s

    def save(self, embs):
        self.owner = np.stack(embs)
        np.save(self.owner_path, self.owner)
