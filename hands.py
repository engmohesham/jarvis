import os
import time
from types import SimpleNamespace

import mediapipe as mp


class SmartHands:
    """MediaPipe Gesture Recognizer: موديل AI متدرّب بيتعرف على الإشارات (كف، قبضة، صباع، ✌️، 👍، 👎)
    بدل الحسابات الهندسية بس — أدق وأثبت. القرصة والاتجاهات لسه بالهندسة لأنها مش في الموديل."""

    def __init__(self, model_path, detect_conf=0.6):
        from mediapipe.tasks.python import BaseOptions, vision
        self.rec = vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=detect_conf, min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5))
        self.ts = 0

    def process(self, rgb):
        self.ts = max(self.ts + 1, int(time.monotonic() * 1000))
        r = self.rec.recognize_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), self.ts)
        hands, hd = [], []
        for i, lms in enumerate(r.hand_landmarks):
            g = r.gestures[i][0] if i < len(r.gestures) and r.gestures[i] else None
            hands.append(SimpleNamespace(landmark=lms, ml=(g.category_name, g.score) if g else None))
            score = r.handedness[i][0].score if i < len(r.handedness) and r.handedness[i] else 1.0
            hd.append(SimpleNamespace(classification=[SimpleNamespace(score=score)]))
        return SimpleNamespace(multi_hand_landmarks=hands or None, multi_handedness=hd)


def create(models_dir, cfg):
    path = os.path.join(models_dir, "gesture_recognizer.task")
    if cfg.get("smart_model", True) and os.path.exists(path):
        print("[i] موديل الإشارات الذكي شغال (MediaPipe Gesture Recognizer)")
        return SmartHands(path, cfg.get("hand_confidence", 0.75) * 0.8)
    return mp.solutions.hands.Hands(max_num_hands=2, model_complexity=1,
                                    min_detection_confidence=cfg.get("hand_confidence", 0.75),
                                    min_tracking_confidence=0.6)
